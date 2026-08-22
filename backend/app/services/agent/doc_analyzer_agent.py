"""
Document Analyzer Agent — analyzes uploaded financial documents (invoices, receipts, P&L extracts, balance sheets).
"""
from app.services.agent.state import AgentState
from app.services.agent.prompts import DOC_ANALYZER_SYSTEM_PROMPT
from app.services.llm_client import call_llm


def doc_analyzer_agent(state: AgentState) -> dict:
    file_data = state.get("file_data")
    if not file_data:
        return {
            **state,
            "ai_response": "📎 Please attach a PDF document or invoice image to analyze."
        }
    
    # Placeholder for Phase 3 document analysis
    user_prompt = (
        f"User query about document: {state['prompt']}\n"
        f"Attached file: {file_data.get('filename', 'document')}\n\n"
        f"Provide a preliminary analysis summary."
    )
    
    response = call_llm(
        system_prompt=DOC_ANALYZER_SYSTEM_PROMPT,
        user_prompt=user_prompt
    )
    
    return {
        **state,
        "ai_response": response.get("text", "Document received."),
        "metadata": {
            "file_analyzed": file_data.get("filename"),
            "model_name": response.get("model_name"),
            "input_tokens": response.get("input_tokens", 0),
            "output_tokens": response.get("output_tokens", 0),
            "cost_usd": response.get("cost_usd", 0.0),
        }
    }
