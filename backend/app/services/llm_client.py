import time
from app.core.config import settings


def call_llm(system_prompt: str, user_prompt: str, max_tokens: int = 4000) -> dict:
    """
    Calls the configured LLM provider and returns the response.
    Supports two providers:
      - 'openai': Any OpenAI-compatible API (Gemini, OpenAI, Kimi, DeepSeek, etc.)
      - 'anthropic': Anthropic Claude API (Haiku, Sonnet, Opus)

    Returns:
    {
        "text": "narrative...",
        "token_count": 850,
        "duration_ms": 2150,
        "model_name": "claude-haiku-3-5-20241022",
        "temperature": 0.3
    }
    """
    if not settings.LLM_API_KEY:
        raise ValueError("LLM_API_KEY is not configured in environment variables.")

    provider = settings.LLM_PROVIDER.lower()

    if provider == "anthropic":
        return _call_anthropic(system_prompt, user_prompt, max_tokens=max_tokens)
    else:
        return _call_openai_compatible(system_prompt, user_prompt, max_tokens=max_tokens)


def _call_openai_compatible(system_prompt: str, user_prompt: str, max_tokens: int = 4000) -> dict:
    """Calls any OpenAI-compatible API (Gemini, OpenAI, Kimi, DeepSeek, etc.)."""
    from openai import OpenAI

    client = OpenAI(
        api_key=settings.LLM_API_KEY,
        base_url=settings.LLM_BASE_URL,
    )

    start_time = time.time()

    response = client.chat.completions.create(
        model=settings.LLM_MODEL,
        temperature=settings.LLM_TEMPERATURE,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        max_tokens=max_tokens,
    )

    duration_ms = int((time.time() - start_time) * 1000)

    token_count = 0
    if response.usage and response.usage.completion_tokens:
        token_count = response.usage.completion_tokens

    content = ""
    if response.choices and len(response.choices) > 0:
        content = response.choices[0].message.content or ""

    return {
        "text": content,
        "token_count": token_count,
        "duration_ms": duration_ms,
        "model_name": settings.LLM_MODEL,
        "temperature": settings.LLM_TEMPERATURE,
    }


def _call_anthropic(system_prompt: str, user_prompt: str, max_tokens: int = 4000) -> dict:
    """Calls Anthropic's Claude API directly using the anthropic SDK."""
    from anthropic import Anthropic

    client = Anthropic(api_key=settings.LLM_API_KEY)

    start_time = time.time()

    # Build kwargs — temperature support varies by SDK version
    create_kwargs = dict(
        model=settings.LLM_MODEL,
        max_tokens=max_tokens,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )
    try:
        response = client.messages.create(temperature=settings.LLM_TEMPERATURE, **create_kwargs)
    except TypeError:
        # Older SDK: pass temperature via extra_body
        create_kwargs["extra_body"] = {"temperature": settings.LLM_TEMPERATURE}
        response = client.messages.create(**create_kwargs)

    duration_ms = int((time.time() - start_time) * 1000)

    token_count = 0
    if response.usage:
        token_count = response.usage.output_tokens or 0

    content = ""
    if response.content and len(response.content) > 0:
        content = response.content[0].text or ""

    return {
        "text": content,
        "token_count": token_count,
        "duration_ms": duration_ms,
        "model_name": settings.LLM_MODEL,
        "temperature": settings.LLM_TEMPERATURE,
    }


# ─── Tool-Calling Extension (for AI Agent) ──────────────────────────

def call_llm_with_tools(
    system_prompt: str,
    user_prompt: str,
    tools: list[dict],
    messages: list[dict] | None = None,
) -> dict:
    """
    Calls the LLM with native tool-calling support.
    Works with BOTH providers (OpenAI/Gemini/Groq and Anthropic).

    Args:
        system_prompt: The system instruction
        user_prompt: The user's message (used if messages is None)
        tools: List of tool definitions in OpenAI format:
            [{"type": "function", "function": {"name": "...", "description": "...", "parameters": {...}}}]
        messages: Optional full message history.

    Returns:
        {
            "text": "any text response from model",
            "tool_calls": [{"name": "tool_name", "arguments": {...}}],
            "token_count": 150,
            "duration_ms": 800,
            "model_name": "gemini-2.0-flash",
            "temperature": 0.3
        }
    """
    if not settings.LLM_API_KEY:
        raise ValueError("LLM_API_KEY is not configured in environment variables.")

    provider = settings.LLM_PROVIDER.lower()

    if provider == "anthropic":
        return _call_anthropic_with_tools(system_prompt, user_prompt, tools, messages)
    else:
        return _call_openai_with_tools(system_prompt, user_prompt, tools, messages)


def _call_openai_with_tools(
    system_prompt: str, user_prompt: str, tools: list[dict], messages: list[dict] | None
) -> dict:
    """Native tool calling for OpenAI-compatible APIs (Gemini, OpenAI, Groq, DeepSeek)."""
    import json as json_module
    from openai import OpenAI

    client = OpenAI(
        api_key=settings.LLM_API_KEY,
        base_url=settings.LLM_BASE_URL,
    )

    if messages is None:
        messages = [{"role": "user", "content": user_prompt}]

    all_messages = [{"role": "system", "content": system_prompt}] + messages

    start_time = time.time()
    response = client.chat.completions.create(
        model=settings.LLM_MODEL,
        temperature=settings.LLM_TEMPERATURE,
        messages=all_messages,
        tools=tools,
        max_tokens=2500,
    )
    duration_ms = int((time.time() - start_time) * 1000)

    token_count = 0
    if response.usage and response.usage.completion_tokens:
        token_count = response.usage.completion_tokens

    text = ""
    if response.choices and response.choices[0].message.content:
        text = response.choices[0].message.content

    parsed_tool_calls = []
    if response.choices and response.choices[0].message.tool_calls:
        for tc in response.choices[0].message.tool_calls:
            try:
                args = json_module.loads(tc.function.arguments) if isinstance(tc.function.arguments, str) else tc.function.arguments
            except Exception:
                args = {}
            parsed_tool_calls.append({
                "name": tc.function.name,
                "arguments": args,
            })

    return {
        "text": text,
        "tool_calls": parsed_tool_calls,
        "token_count": token_count,
        "duration_ms": duration_ms,
        "model_name": settings.LLM_MODEL,
        "temperature": settings.LLM_TEMPERATURE,
    }


def _call_anthropic_with_tools(
    system_prompt: str, user_prompt: str, tools: list[dict], messages: list[dict] | None
) -> dict:
    """Native tool calling for Anthropic Claude."""
    from anthropic import Anthropic

    client = Anthropic(api_key=settings.LLM_API_KEY)

    if messages is None:
        messages = [{"role": "user", "content": user_prompt}]

    anthropic_tools = []
    for t in tools:
        func = t.get("function", {})
        anthropic_tools.append({
            "name": func.get("name"),
            "description": func.get("description", ""),
            "input_schema": func.get("parameters", {"type": "object", "properties": {}}),
        })

    start_time = time.time()
    # Build kwargs — temperature support varies by SDK version
    create_kwargs = dict(
        model=settings.LLM_MODEL,
        max_tokens=2500,
        system=system_prompt,
        messages=messages,
        tools=anthropic_tools,
    )
    try:
        response = client.messages.create(temperature=settings.LLM_TEMPERATURE, **create_kwargs)
    except TypeError:
        # Older SDK: pass temperature via extra_body
        create_kwargs["extra_body"] = {"temperature": settings.LLM_TEMPERATURE}
        response = client.messages.create(**create_kwargs)
    duration_ms = int((time.time() - start_time) * 1000)

    token_count = 0
    if response.usage:
        token_count = response.usage.output_tokens or 0

    text = ""
    parsed_tool_calls = []
    for block in response.content:
        if getattr(block, "type", None) == "text":
            text = block.text
        elif getattr(block, "type", None) == "tool_use":
            parsed_tool_calls.append({
                "name": block.name,
                "arguments": block.input if isinstance(block.input, dict) else {},
            })

    return {
        "text": text,
        "tool_calls": parsed_tool_calls,
        "token_count": token_count,
        "duration_ms": duration_ms,
        "model_name": settings.LLM_MODEL,
        "temperature": settings.LLM_TEMPERATURE,
    }

