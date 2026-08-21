"""
Router node for classifying user intent and selecting the right agent.
Prioritizes active wizard state machines over generic file and text classification.
"""
from app.services.agent.state import AgentState
from app.services.llm_client import call_llm

ROUTER_SYSTEM_PROMPT = """You are an intent router for a CFO dashboard AI assistant.

Available agents:
- chat: General conversation, explaining accounting concepts, financial terms, greetings, advice.
- financial: Questions about the company's OWN financial data — P&L, Balance Sheet, Cash Flow, Ratios, ledger balances, debtors/creditors, sales/purchase trends, expense breakdowns. Also ANY follow-up questions related to financial data (e.g. "make it more detailed", "why did profit drop?", "give me more details", "breakdown the expenses", "compare it with last year").
- report: Requests to GENERATE or CREATE a formatted report — "generate monthly health report", "create expense analysis", "make a board summary".
- pdf: Requests to create, compile, write, or generate a PDF document from notes, text, or a topic — "make a pdf", "convert this to pdf", "create pdf document", "write a document on X".
- slides: Requests to create a PowerPoint/PPT presentation — "make a board presentation", "create investor slides", "make presentation deck".
- search: Questions requiring live internet search, external current events, live information, weather, market news, government policies, competitor info, or any general web lookup.
- doc_analyzer: When user uploaded a document (PDF or receipt) specifically for extraction and analysis.

CRITICAL RULES:
1. If the question asks about company data OR is a follow-up to a financial query ("make it more detailed", "why?", "explain that") → "financial"
2. If the question asks to CREATE/GENERATE a company financial report (health, expense, revenue, board summary) → "report"
3. If the question asks to CREATE/GENERATE a PDF document or compile notes/text into PDF → "pdf"
4. If the question asks to CREATE/MAKE slides/presentation → "slides"
5. If the question asks for live internet information, current events, weather, external news, or web research → "search"
6. If the question is conversational or general conceptual explanation without web lookup → "chat"

Return ONLY one word: chat, financial, report, pdf, slides, search, or doc_analyzer"""


def router_node(state: AgentState) -> dict:
    if state.get("agent") and state["agent"] != "auto":
        return {**state}
    
    # 1. Wizard State Check (Top Priority): Keep user inside active multi-step wizard
    chat_history = state.get("chat_history") or []
    last_assistant = next((m for m in reversed(chat_history) if m.get("role") == "assistant"), None)
    if last_assistant:
        meta = last_assistant.get("metadata") or {}
        w_state = meta.get("wizard_state") or {}
        if w_state.get("stage") in ("await_preferences", "await_images") and last_assistant.get("agent_type") == "slides":
            return {**state, "agent": "slides"}
    
    # 2. Standalone file attachment for document analysis
    if state.get("file_data") and not state.get("file_refs"):
        return {**state, "agent": "doc_analyzer"}
    
    # 3. LLM Intent Classification
    context_prefix = ""
    if chat_history:
        recent = chat_history[-3:]
        lines = []
        for msg in recent:
            role = "User" if msg.get("role") == "user" else "Assistant"
            content = msg.get("content", "")
            lines.append(f"{role}: {content[:150]}")
        context_prefix = "Recent conversation context:\n" + "\n".join(lines) + "\n\n"
    
    user_prompt = f"{context_prefix}Current user message: {state['prompt']}"
    
    llm_response = call_llm(
        system_prompt=ROUTER_SYSTEM_PROMPT,
        user_prompt=user_prompt
    )
    
    detected = llm_response.get("text", "").strip().lower()
    valid = {"chat", "financial", "report", "pdf", "slides", "search", "doc_analyzer"}
    
    return {**state, "agent": detected if detected in valid else "chat"}

