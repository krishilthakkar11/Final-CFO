"""
PDF Agent — general-purpose document synthesis and PDF generator.
Transforms any user-pasted text, financial notes, brief, or topic into a structured executive PDF document.
"""
import re
from app.services.agent.state import AgentState
from app.services.agent.prompts import PDF_SYSTEM_PROMPT
from app.services.llm_client import call_llm


def pdf_agent(state: AgentState) -> dict:
    prompt = state.get("prompt", "").strip()
    chat_history = state.get("chat_history") or []
    
    # 1. Build context from recent history if helpful
    history_text = ""
    if chat_history:
        history_lines = []
        for msg in chat_history[-4:]:
            role = "User" if msg.get("role") == "user" else "Assistant"
            content = msg.get("content", "")
            # Only include non-massive snippets
            history_lines.append(f"{role}: {content[:300]}")
        if history_lines:
            history_text = "Previous conversation context:\n" + "\n".join(history_lines) + "\n\n"

    user_prompt = f"{history_text}Compile the following into a structured, executive PDF document:\n\n{prompt}"
    
    # 2. Invoke LLM to generate structured document Markdown
    llm_response = call_llm(
        system_prompt=PDF_SYSTEM_PROMPT,
        user_prompt=user_prompt
    )
    
    raw_doc = llm_response.get("text", "").strip()
    
    # Strip accidental code block markdown wrappers if present
    if raw_doc.startswith("```markdown"):
        raw_doc = raw_doc[11:].strip()
    elif raw_doc.startswith("```"):
        raw_doc = raw_doc[3:].strip()
    if raw_doc.endswith("```"):
        raw_doc = raw_doc[:-3].strip()

    # Extract title from first line if # Title exists
    first_line = raw_doc.split("\n")[0].strip() if raw_doc else "Document"
    clean_title = re.sub(r'^#+\s*', '', first_line).strip()
    if not clean_title:
        clean_title = "Executive Document"

    # 3. Format response with immediate download button and full document body
    response_text = (
        f"## 📄 PDF Document Generated ✅\n\n"
        f"**Title:** {clean_title}\n\n"
        f"📥 **Download:** [Download PDF Document](/api/v1/agent/messages/latest/pdf)\n\n"
        f"---\n\n"
        f"{raw_doc}"
    )

    return {
        **state,
        "ai_response": response_text,
        "metadata": {
            "pdf_export": True,
            "document_title": clean_title,
            "download_url": "/api/v1/agent/messages/latest/pdf",
            "model_name": llm_response.get("model_name"),
            "token_count": llm_response.get("token_count"),
            "duration_ms": llm_response.get("duration_ms"),
        }
    }
