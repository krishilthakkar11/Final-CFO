"""
General chat agent — handles conceptual finance questions, explanations, greetings.
"""
from app.services.agent.state import AgentState
from app.services.agent.prompts import CHAT_SYSTEM_PROMPT
from app.services.llm_client import call_llm


def chat_agent(state: AgentState) -> dict:
    history_text = ""
    if state.get("chat_history"):
        history_lines = []
        for msg in state["chat_history"]:
            role = "User" if msg.get("role") == "user" else "Assistant"
            history_lines.append(f"{role}: {msg.get('content', '')}")
        history_text = "Previous conversation:\n" + "\n".join(history_lines) + "\n\n"
    
    user_prompt = f"{history_text}User: {state['prompt']}"
    
    llm_response = call_llm(
        system_prompt=CHAT_SYSTEM_PROMPT,
        user_prompt=user_prompt
    )
    
    return {
        **state,
        "ai_response": llm_response.get("text", ""),
        "metadata": {
            "model_name": llm_response.get("model_name"),
            "token_count": llm_response.get("token_count"),
            "duration_ms": llm_response.get("duration_ms"),
        }
    }
