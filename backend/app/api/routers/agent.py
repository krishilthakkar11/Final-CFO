import os
import re
import uuid
import datetime
from typing import Annotated, Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.config import settings
from app.api.deps import get_current_user
from app.models.user import User
from app.models.company import Company
from app.models.user_company import UserCompanyAssociation
from app.models.agent_conversation import AgentConversation
from app.models.agent_message import AgentMessage
from app.models.ai_usage_log import AiUsageLog
from app.services.agent.graph import agent_graph

router = APIRouter()


class ChatRequest(BaseModel):
    conversation_id: Optional[str] = None
    company_id: Optional[str] = None
    prompt: str
    agent: str = "auto"
    file_refs: Optional[List[str]] = None


class ChatResponse(BaseModel):
    conversation_id: str
    response: str
    agent_used: str
    metadata: Optional[dict] = None


class UpdateConversationRequest(BaseModel):
    title: str


def validate_company_access(db: Session, company_id: str, user: User):
    company = db.query(Company).filter(Company.company_id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    if user.is_super_admin:
        return company
    assoc = db.query(UserCompanyAssociation).filter(
        UserCompanyAssociation.user_id == user.user_id,
        UserCompanyAssociation.company_id == company_id,
    ).first()
    if not assoc:
        raise HTTPException(status_code=403, detail="No access to this company")
    return company


@router.post("/chat", response_model=ChatResponse)
def agent_chat(
    req: ChatRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    target_company_id = None
    if req.company_id and req.company_id.strip() and req.company_id.strip().lower() != "general":
        target_company_id = req.company_id.strip()
        validate_company_access(db, target_company_id, current_user)
    
    # 1. Retrieve or initialize conversation (scoped by user_id and company_id)
    if req.conversation_id:
        try:
            conv_uuid = uuid.UUID(req.conversation_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid conversation_id format")
            
        conversation = db.query(AgentConversation).filter(
            AgentConversation.id == conv_uuid,
            AgentConversation.user_id == current_user.user_id,
        ).first()
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found or access denied")
        if target_company_id and not conversation.company_id:
            # Associate general conversation with company if selected later
            conversation.company_id = target_company_id
            db.commit()
    else:
        title_summary = req.prompt.strip()[:60] if len(req.prompt.strip()) > 3 else "New Financial Query"
        conversation = AgentConversation(
            user_id=current_user.user_id,
            company_id=target_company_id,
            title=title_summary,
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
    
    # 2. Persist user prompt with attached file references
    user_message = AgentMessage(
        conversation_id=conversation.id,
        role="user",
        content=req.prompt,
        agent_type=req.agent,
        metadata_json={"file_refs": req.file_refs} if req.file_refs else None,
    )
    db.add(user_message)
    db.commit()
    
    # 3. Retrieve recent message history (last 20 messages)
    history_rows = (
        db.query(AgentMessage)
        .filter(AgentMessage.conversation_id == conversation.id)
        .order_by(AgentMessage.created_at.asc())
        .limit(20)
        .all()
    )
    chat_history = [
        {
            "role": m.role,
            "content": m.content,
            "metadata": m.metadata_json,
            "agent_type": m.agent_type,
        }
        for m in history_rows
    ]
    
    # 4. Check if user asked to export previous analysis to PDF or PPTX
    import re
    is_pdf_export_request = bool(re.search(
        r'\b(make|convert|export|generate|download|give me|send me|banao|get)\b.*\b(pdf)\b|\bpdf\s*(export|download|report|file|banao)\b',
        req.prompt.lower()
    ))
    is_pptx_export_request = bool(re.search(
        r'\b(make|convert|export|generate|download|give me|send me|banao|get)\b.*\b(ppt|pptx|slides|powerpoint|presentation)\b|\b(ppt|pptx|slides)\s*(export|download|file|banao)\b',
        req.prompt.lower()
    ))
    
    last_assistant_msg = next((m for m in reversed(history_rows) if m.role == "assistant"), None)
    
    if is_pdf_export_request and last_assistant_msg:
        ai_content = (
            f"## 📄 PDF Export Generated ✅\n\n"
            f"Your previous analysis has been compiled into a professional PDF report.\n\n"
            f"📥 **Download:** [Download PDF Report](/api/v1/agent/messages/{last_assistant_msg.id}/pdf)"
        )
        agent_used = "report"
        meta = {
            "pdf_export": True,
            "source_message_id": str(last_assistant_msg.id),
            "download_url": f"/api/v1/agent/messages/{last_assistant_msg.id}/pdf",
        }
    elif is_pptx_export_request and last_assistant_msg:
        ai_content = (
            f"## 📊 Presentation Deck Generated ✅\n\n"
            f"Your previous analysis has been formatted into a 16:9 widescreen PowerPoint deck.\n\n"
            f"📥 **Download:** [Download Presentation Deck (.pptx)](/api/v1/agent/messages/{last_assistant_msg.id}/pptx)"
        )
        agent_used = "slides"
        meta = {
            "pptx_export": True,
            "source_message_id": str(last_assistant_msg.id),
            "download_url": f"/api/v1/agent/messages/{last_assistant_msg.id}/pptx",
        }
    else:
        # Invoke LangGraph pipeline with file_refs
        initial_state = {
            "prompt": req.prompt,
            "agent": req.agent,
            "ai_response": "",
            "conversation_id": str(conversation.id),
            "company_id": target_company_id,
            "user_id": str(current_user.user_id),
            "metadata": {"file_refs": req.file_refs} if req.file_refs else None,
            "chat_history": chat_history,
            "file_data": None,
            "file_refs": req.file_refs or [],
        }
        
        result = agent_graph.invoke(initial_state)
        meta = result.get("metadata")
        ai_content = result.get("ai_response") or "I was unable to generate a response. Please try rephrasing your question."
        agent_used = result.get("agent") or "chat"
    
    # 5. Persist assistant response without storing bloated raw payloads
    meta_to_store = None
    if isinstance(meta, dict):
        meta_to_store = {k: v for k, v in meta.items() if k != "raw_data"}
        if req.file_refs:
            meta_to_store["file_refs"] = req.file_refs
    
    assistant_message = AgentMessage(
        conversation_id=conversation.id,
        role="assistant",
        content=ai_content,
        agent_type=agent_used,
        metadata_json=meta_to_store,
        model_name=meta.get("model_name") if isinstance(meta, dict) else None,
        token_count=meta.get("token_count") if isinstance(meta, dict) else None,
        duration_ms=meta.get("duration_ms") if isinstance(meta, dict) else None,
    )
    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)
    
    # Replace temporary link with real message ID
    if "/messages/latest/pptx" in assistant_message.content:
        assistant_message.content = assistant_message.content.replace(
            "/messages/latest/pptx",
            f"/messages/{assistant_message.id}/pptx"
        )
        ai_content = assistant_message.content
        if isinstance(meta, dict) and meta.get("download_url"):
            meta["download_url"] = f"/api/v1/agent/messages/{assistant_message.id}/pptx"
        db.commit()

    if "/messages/latest/pdf" in assistant_message.content:
        assistant_message.content = assistant_message.content.replace(
            "/messages/latest/pdf",
            f"/messages/{assistant_message.id}/pdf"
        )
        ai_content = assistant_message.content
        if isinstance(meta, dict) and meta.get("download_url"):
            meta["download_url"] = f"/api/v1/agent/messages/{assistant_message.id}/pdf"
        db.commit()
    
    conversation.updated_at = datetime.datetime.utcnow()
    db.commit()
    
    # 6. Log cost to ai_usage_log (if cost data available)
    if isinstance(meta, dict) and meta.get("cost_usd") is not None:
        try:
            usage_row = AiUsageLog(
                model_name=meta.get("model_name"),
                agent_type=agent_used,
                input_tokens=meta.get("input_tokens") or 0,
                output_tokens=meta.get("output_tokens") or (meta.get("token_count") or 0),
                cost_usd=meta.get("cost_usd", 0.0),
            )
            db.add(usage_row)
            db.commit()
        except Exception as log_err:
            # Non-fatal — never break the chat response over a logging failure
            print(f"[usage_log] Failed to log usage: {log_err}")

    return ChatResponse(
        conversation_id=str(conversation.id),
        response=ai_content,
        agent_used=agent_used,
        metadata=meta,
    )


@router.get("/usage-stats")
def get_usage_stats(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    """
    Returns AI API usage statistics:
    - budget_usd: configured spending budget (AI_BUDGET_USD in .env)
    - total_spent_usd: cumulative cost tracked by this app
    - remaining_usd: budget - spent
    - total_calls: total number of AI agent invocations logged
    - last_call_cost_usd: cost of the most recent call
    """
    from sqlalchemy import func

    total_spent = db.query(func.coalesce(func.sum(AiUsageLog.cost_usd), 0.0)).scalar() or 0.0
    total_calls = db.query(func.count(AiUsageLog.id)).scalar() or 0

    last_row = (
        db.query(AiUsageLog)
        .order_by(AiUsageLog.created_at.desc())
        .first()
    )
    last_call_cost = last_row.cost_usd if last_row else 0.0

    budget = settings.AI_BUDGET_USD
    remaining = max(0.0, budget - total_spent)

    return {
        "budget_usd": round(budget, 4),
        "total_spent_usd": round(total_spent, 6),
        "remaining_usd": round(remaining, 6),
        "total_calls": total_calls,
        "last_call_cost_usd": round(last_call_cost, 6),
        "low_balance": remaining < (budget * 0.20),  # warn at 20% remaining
    }


@router.post("/upload")
async def upload_agent_file(
    file: UploadFile = File(...),
    company_id: Annotated[Optional[str], Form()] = None,
    conversation_id: Annotated[Optional[str], Form()] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Dedicated secure multipart upload endpoint for images and attachments.
    Validates MIME type, file size (<10MB), and scopes file to company/conversation.
    """
    target_company_id = "general"
    if company_id and company_id.strip() and company_id.strip().lower() != "general":
        target_company_id = company_id.strip()
        validate_company_access(db, target_company_id, current_user)
    
    allowed_types = {"image/jpeg", "image/png", "image/webp", "image/gif", "image/bmp", "application/pdf"}
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file.content_type}. Allowed: PNG, JPEG, WEBP, GIF, PDF."
        )

    contents = await file.read()
    if len(contents) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File exceeds maximum size limit of 10MB")

    # Absolute base upload directory
    base_backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    base_upload_dir = os.path.join(base_backend_dir, "scratch", "uploads", str(target_company_id))
    if conversation_id:
        base_upload_dir = os.path.join(base_upload_dir, str(conversation_id))
    os.makedirs(base_upload_dir, exist_ok=True)

    clean_filename = re.sub(r'[^a-zA-Z0-9_.-]', '_', file.filename or "upload.png")
    unique_filename = f"{uuid.uuid4().hex[:8]}_{clean_filename}"
    file_path = os.path.abspath(os.path.join(base_upload_dir, unique_filename))

    with open(file_path, "wb") as f:
        f.write(contents)

    # Relative serving path for frontend previews
    rel_path = os.path.relpath(file_path, base_backend_dir).replace("\\", "/")

    return {
        "status": "success",
        "filename": file.filename,
        "file_path": file_path,
        "relative_url": f"/api/v1/agent/files/{rel_path}",
        "content_type": file.content_type,
        "size_bytes": len(contents)
    }


@router.get("/files/{file_rel_path:path}")
def get_uploaded_file(
    file_rel_path: str,
    current_user: Annotated[User, Depends(get_current_user)],
):
    from fastapi.responses import FileResponse
    base_backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    safe_target = os.path.abspath(os.path.join(base_backend_dir, file_rel_path))
    
    # Path traversal protection
    if not safe_target.startswith(base_backend_dir) or not os.path.exists(safe_target):
        raise HTTPException(status_code=404, detail="File not found")
        
    return FileResponse(safe_target)


@router.get("/messages/{message_id}/pdf")
def download_message_pdf(
    message_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    import re
    from fastapi.responses import Response
    from app.services.report_pdf_service import build_message_analysis_pdf

    try:
        msg_uuid = uuid.UUID(message_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid message_id format")

    message = db.query(AgentMessage).filter(AgentMessage.id == msg_uuid).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")

    conversation = db.query(AgentConversation).filter(
        AgentConversation.id == message.conversation_id,
        AgentConversation.user_id == current_user.user_id,
    ).first()
    if not conversation:
        raise HTTPException(status_code=403, detail="Access denied to this conversation")

    is_general = not bool(conversation.company_id)
    company = None
    if conversation.company_id:
        company = db.query(Company).filter(Company.company_id == conversation.company_id).first()
    company_name = company.name if (company and company.name) else None

    pdf_bytes = build_message_analysis_pdf(
        company_name=company_name,
        message_content=message.content,
        title=conversation.title or "Financial Analysis Report",
        generated_at=message.created_at.strftime('%d %b %Y') if message.created_at else None,
        is_general=is_general,
    )

    clean_filename = re.sub(r'[^a-zA-Z0-9_-]', '_', conversation.title[:40]) if conversation.title else "Analysis"
    filename = f"Analysis_{clean_filename}.pdf"

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@router.get("/messages/{message_id}/pptx")
def download_message_pptx(
    message_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    import re
    from fastapi.responses import Response
    from app.services.pptx_service import build_presentation_from_markdown

    try:
        msg_uuid = uuid.UUID(message_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid message_id format")

    message = db.query(AgentMessage).filter(AgentMessage.id == msg_uuid).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")

    conversation = db.query(AgentConversation).filter(
        AgentConversation.id == message.conversation_id,
        AgentConversation.user_id == current_user.user_id,
    ).first()
    if not conversation:
        raise HTTPException(status_code=403, detail="Access denied to this conversation")

    company = None
    if conversation.company_id:
        company = db.query(Company).filter(Company.company_id == conversation.company_id).first()
    company_name = company.name if (company and company.name) else "CFO Advisory"

    # Collect image paths from message metadata and conversation history
    image_paths = []
    
    # 1. From the target message metadata
    meta = message.metadata_json or {}
    if meta.get("image_paths"):
        image_paths.extend(meta["image_paths"])
    if meta.get("file_refs"):
        image_paths.extend(meta["file_refs"])
    if meta.get("wizard_state") and meta["wizard_state"].get("image_paths"):
        image_paths.extend(meta["wizard_state"]["image_paths"])

    # 2. From all messages in the conversation (in case user uploaded images across turns)
    all_conv_messages = (
        db.query(AgentMessage)
        .filter(AgentMessage.conversation_id == conversation.id)
        .all()
    )
    for m in all_conv_messages:
        m_meta = m.metadata_json or {}
        if m_meta.get("file_refs"):
            image_paths.extend(m_meta["file_refs"])
        if m_meta.get("image_paths"):
            image_paths.extend(m_meta["image_paths"])

    # Deduplicate and normalize
    seen = set()
    deduped_images = []
    for p in image_paths:
        if p and isinstance(p, str):
            abs_p = os.path.abspath(p)
            if abs_p not in seen and os.path.exists(abs_p):
                seen.add(abs_p)
                deduped_images.append(abs_p)

    pptx_bytes = build_presentation_from_markdown(
        company_name=company_name,
        markdown_content=message.content,
        title=conversation.title or "Financial Performance Review",
        date_str=message.created_at.strftime('%d %B %Y') if message.created_at else None,
        image_paths=deduped_images,
    )

    clean_filename = re.sub(r'[^a-zA-Z0-9_-]', '_', conversation.title[:40]) if conversation.title else "Presentation"
    filename = f"Deck_{clean_filename}.pptx"

    return Response(
        content=pptx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@router.get("/conversations")
def list_conversations(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    company_id: Optional[str] = None,
):
    target_company_id = None
    if company_id and company_id.strip() and company_id.strip().lower() != "general":
        target_company_id = company_id.strip()
        validate_company_access(db, target_company_id, current_user)
        query = db.query(AgentConversation).filter(
            AgentConversation.user_id == current_user.user_id,
            AgentConversation.company_id == target_company_id,
        )
    else:
        query = db.query(AgentConversation).filter(
            AgentConversation.user_id == current_user.user_id,
            AgentConversation.company_id == None,
        )
    
    conversations = query.order_by(AgentConversation.updated_at.desc()).all()
    return [
        {
            "id": str(c.id),
            "title": c.title,
            "company_id": str(c.company_id) if c.company_id else None,
            "created_at": c.created_at.isoformat(),
            "updated_at": c.updated_at.isoformat(),
        }
        for c in conversations
    ]


@router.get("/conversations/{conversation_id}/messages")
def get_messages(
    conversation_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    try:
        conv_uuid = uuid.UUID(conversation_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid conversation_id format")
        
    conversation = db.query(AgentConversation).filter(
        AgentConversation.id == conv_uuid,
        AgentConversation.user_id == current_user.user_id,
    ).first()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found or access denied")
    
    messages = (
        db.query(AgentMessage)
        .filter(AgentMessage.conversation_id == conversation.id)
        .order_by(AgentMessage.created_at.asc())
        .all()
    )
    
    return [
        {
            "id": str(m.id),
            "role": m.role,
            "content": m.content,
            "agent_type": m.agent_type,
            "metadata": m.metadata_json,
            "created_at": m.created_at.isoformat(),
        }
        for m in messages
    ]


@router.put("/conversations/{conversation_id}")
def update_conversation(
    conversation_id: str,
    req: UpdateConversationRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    try:
        conv_uuid = uuid.UUID(conversation_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid conversation_id format")
        
    conversation = db.query(AgentConversation).filter(
        AgentConversation.id == conv_uuid,
        AgentConversation.user_id == current_user.user_id,
    ).first()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
        
    conversation.title = req.title.strip()[:255] if req.title.strip() else "Chat"
    db.commit()
    return {"status": "success", "title": conversation.title}


@router.delete("/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    try:
        conv_uuid = uuid.UUID(conversation_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid conversation_id format")
        
    conversation = db.query(AgentConversation).filter(
        AgentConversation.id == conv_uuid,
        AgentConversation.user_id == current_user.user_id,
    ).first()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
        
    db.delete(conversation)
    db.commit()
    return {"status": "success", "message": "Conversation deleted"}


class TranslateRequest(BaseModel):
    text: str
    target_lang: str = "gu"


class TranslateResponse(BaseModel):
    translated_text: str
    target_lang: str


@router.post("/translate", response_model=TranslateResponse)
def translate_text(
    req: TranslateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
):
    if not req.text or not req.text.strip():
        return TranslateResponse(translated_text="", target_lang=req.target_lang)

    from app.services.llm_client import call_llm

    target_language_name = "Gujarati (ગુજરાતી)" if req.target_lang.lower() in ("gu", "gujarati") else "English"

    system_prompt = (
        f"You are an expert bilingual financial and accounting translator specializing in Indian financial terminology.\n"
        f"Your task is to accurately translate the provided financial analysis text into natural, fluent, and professional {target_language_name}.\n\n"
        "STRICT TRANSLATION RULES:\n"
        "1. Preserve ALL markdown formatting exactly: Headings (##, ###), bullet lists, bold (**...**), blockquotes (>), and markdown tables (| ... |).\n"
        "2. Do NOT alter any numerical values, percentages (%), dates (e.g. 31-Mar-2026), or currency symbols (₹, INR, Rs.).\n"
        "3. Keep well-known standard accounting/financial acronyms recognizable (e.g. EBITDA, P&L, GST, TDS, CAGR, Debtors, Creditors, Net Profit) alongside natural Gujarati equivalents where helpful.\n"
        "4. Do NOT include any conversational preamble or meta-commentary (like 'Here is the translation:'). Return ONLY the translated markdown text."
    )

    try:
        result = call_llm(system_prompt, req.text)
        translated = result.get("text", "").strip()
        return TranslateResponse(translated_text=translated or req.text, target_lang=req.target_lang)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Translation failed: {str(e)}")

