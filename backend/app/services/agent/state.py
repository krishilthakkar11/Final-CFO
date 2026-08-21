"""
AgentState represents the state schema flowing through the LangGraph workflow.
"""
from typing import TypedDict, Optional


class AgentState(TypedDict):
    prompt: str
    agent: str
    ai_response: str
    conversation_id: Optional[str]
    company_id: Optional[str]
    user_id: str
    metadata: Optional[dict]
    chat_history: list
    file_data: Optional[dict]
