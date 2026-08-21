"""
LangGraph state machine configuration for CFO Lens AI Agent.
"""
from langgraph.graph import StateGraph, END
from app.services.agent.state import AgentState
from app.services.agent.router_node import router_node
from app.services.agent.chat_agent import chat_agent
from app.services.agent.financial_agent import financial_agent
from app.services.agent.report_agent import report_agent
from app.services.agent.slides_agent import slides_agent
from app.services.agent.pdf_agent import pdf_agent
from app.services.agent.search_agent import search_agent
from app.services.agent.doc_analyzer_agent import doc_analyzer_agent


def _route_to_agent(state: AgentState) -> str:
    agent = state.get("agent", "chat")
    valid = {"chat", "financial", "report", "slides", "pdf", "search", "doc_analyzer"}
    return agent if agent in valid else "chat"


workflow = StateGraph(AgentState)

workflow.add_node("router", router_node)
workflow.add_node("chat", chat_agent)
workflow.add_node("financial", financial_agent)
workflow.add_node("report", report_agent)
workflow.add_node("slides", slides_agent)
workflow.add_node("pdf", pdf_agent)
workflow.add_node("search", search_agent)
workflow.add_node("doc_analyzer", doc_analyzer_agent)

workflow.set_entry_point("router")
workflow.add_conditional_edges(
    "router",
    _route_to_agent,
    {
        "chat": "chat",
        "financial": "financial",
        "report": "report",
        "slides": "slides",
        "pdf": "pdf",
        "search": "search",
        "doc_analyzer": "doc_analyzer",
    }
)

workflow.add_edge("chat", END)
workflow.add_edge("financial", END)
workflow.add_edge("report", END)
workflow.add_edge("slides", END)
workflow.add_edge("pdf", END)
workflow.add_edge("search", END)
workflow.add_edge("doc_analyzer", END)

agent_graph = workflow.compile()

