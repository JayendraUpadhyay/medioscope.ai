"""Small OpenAI-compatible chat-completions helper."""

import httpx

from ..config import settings


class LLMError(RuntimeError):
    """Represent an unavailable or invalid LLM response."""


async def chat_completion(messages: list[dict], json_mode: bool = False) -> str:
    """Request an assistant message from the configured compatible API."""
    if not settings.llm_base_url or not settings.llm_api_key or not settings.llm_model:
        raise LLMError("LLM_BASE_URL, LLM_API_KEY, and LLM_MODEL are required for LLM analysis.")
    payload: dict = {"model": settings.llm_model, "messages": messages, "temperature": 0.2}
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    endpoint = f"{settings.llm_base_url.rstrip('/')}/chat/completions"
    try:
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                endpoint,
                json=payload,
                headers={"Authorization": f"Bearer {settings.llm_api_key}", "Content-Type": "application/json"},
            )
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"]
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        raise LLMError(f"LLM chat completion failed: {exc}") from exc
    if not isinstance(content, str) or not content.strip():
        raise LLMError("LLM returned an empty message.")
    return content
