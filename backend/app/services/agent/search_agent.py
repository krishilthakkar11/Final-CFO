"""
Search Agent — searches the live web using Tavily API for GST rates, tax laws, RBI updates, and market context.
"""
from app.services.agent.state import AgentState
from app.services.agent.prompts import SEARCH_SYSTEM_PROMPT
from app.services.llm_client import call_llm
from app.core.config import settings


def search_agent(state: AgentState) -> dict:
    search_results = ""
    
    if settings.TAVILY_API_KEY:
        try:
            from tavily import TavilyClient
            client = TavilyClient(api_key=settings.TAVILY_API_KEY)
            results = client.search(query=state["prompt"], search_depth="basic", max_results=5)
            for i, r in enumerate(results.get("results", []), 1):
                title = r.get("title", "Source")
                content = r.get("content", "")
                url = r.get("url", "")
                search_results += f"\n[{i}] {title}\n{content}\nSource: {url}\n"
        except Exception as e:
            search_results = f"(Web search encounter: {str(e)})"
    else:
        search_results = "(TAVILY_API_KEY is not configured in the environment. Proceeding with general model knowledge.)"
    
    user_prompt = (
        f"User Query: {state['prompt']}\n\n"
        f"Web Search Context:\n{search_results}\n\n"
        f"Provide an informative, accurate, and structured answer. Cite reliable sources with markdown links [Source](URL) where applicable."
    )
    
    response = call_llm(
        system_prompt=SEARCH_SYSTEM_PROMPT,
        user_prompt=user_prompt
    )
    
    return {
        **state,
        "ai_response": response.get("text", ""),
        "metadata": {
            "search_performed": bool(settings.TAVILY_API_KEY),
            "model_name": response.get("model_name"),
            "token_count": response.get("token_count"),
            "input_tokens": response.get("input_tokens", 0),
            "output_tokens": response.get("output_tokens", 0),
            "cost_usd": response.get("cost_usd", 0.0),
            "duration_ms": response.get("duration_ms"),
        }
    }
