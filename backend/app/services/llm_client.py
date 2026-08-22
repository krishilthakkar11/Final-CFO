import time
from app.core.config import settings

# ─── Pricing map (USD per million tokens) ────────────────────────────────────
# Keys are model name prefixes (lowercased). First match wins.
_PRICING_MAP = [
    # Claude Haiku 4.5 / haiku-4
    ("claude-haiku-4",   {"input": 0.80,  "output": 4.00}),
    # Claude Haiku 3.5 / haiku-3
    ("claude-haiku-3",   {"input": 0.80,  "output": 4.00}),
    # Claude Sonnet 3.5 / 3.7 / 4
    ("claude-sonnet",    {"input": 3.00,  "output": 15.00}),
    # Claude Opus 4
    ("claude-opus",      {"input": 15.00, "output": 75.00}),
    # Gemini 2.0 Flash
    ("gemini-2.0-flash", {"input": 0.075, "output": 0.30}),
    # Gemini 1.5 Flash
    ("gemini-1.5-flash", {"input": 0.075, "output": 0.30}),
    # Gemini 1.5 Pro
    ("gemini-1.5-pro",   {"input": 1.25,  "output": 5.00}),
    # Generic GPT-4o
    ("gpt-4o",           {"input": 2.50,  "output": 10.00}),
    # Fallback
    ("default",          {"input": 1.00,  "output": 4.00}),
]


def _calculate_cost(model_name: str, input_tokens: int, output_tokens: int) -> float:
    """Calculate USD cost for a given model and token counts."""
    model_lower = (model_name or "").lower()
    rates = next(
        (r for key, r in _PRICING_MAP if model_lower.startswith(key)),
        _PRICING_MAP[-1][1],  # fallback
    )
    cost = (input_tokens / 1_000_000 * rates["input"]) + (output_tokens / 1_000_000 * rates["output"])
    return round(cost, 8)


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

    input_tokens = 0
    output_tokens = 0
    if response.usage:
        input_tokens = response.usage.prompt_tokens or 0
        output_tokens = response.usage.completion_tokens or 0

    content = ""
    if response.choices and len(response.choices) > 0:
        content = response.choices[0].message.content or ""

    cost_usd = _calculate_cost(settings.LLM_MODEL, input_tokens, output_tokens)

    return {
        "text": content,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "token_count": output_tokens,  # kept for backward compat
        "cost_usd": cost_usd,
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

    input_tokens = 0
    output_tokens = 0
    if response.usage:
        input_tokens = response.usage.input_tokens or 0
        output_tokens = response.usage.output_tokens or 0

    content = ""
    if response.content and len(response.content) > 0:
        content = response.content[0].text or ""

    cost_usd = _calculate_cost(settings.LLM_MODEL, input_tokens, output_tokens)

    return {
        "text": content,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "token_count": output_tokens,  # kept for backward compat
        "cost_usd": cost_usd,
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

    input_tokens = 0
    output_tokens = 0
    if response.usage:
        input_tokens = response.usage.prompt_tokens or 0
        output_tokens = response.usage.completion_tokens or 0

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

    cost_usd = _calculate_cost(settings.LLM_MODEL, input_tokens, output_tokens)

    return {
        "text": text,
        "tool_calls": parsed_tool_calls,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "token_count": output_tokens,  # kept for backward compat
        "cost_usd": cost_usd,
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

    input_tokens = 0
    output_tokens = 0
    if response.usage:
        input_tokens = response.usage.input_tokens or 0
        output_tokens = response.usage.output_tokens or 0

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

    cost_usd = _calculate_cost(settings.LLM_MODEL, input_tokens, output_tokens)

    return {
        "text": text,
        "tool_calls": parsed_tool_calls,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "token_count": output_tokens,  # kept for backward compat
        "cost_usd": cost_usd,
        "duration_ms": duration_ms,
        "model_name": settings.LLM_MODEL,
        "temperature": settings.LLM_TEMPERATURE,
    }

