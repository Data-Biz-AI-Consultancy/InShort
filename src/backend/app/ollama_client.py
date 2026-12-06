"""Ollama Cloud OpenAI-compatible chat client."""

from __future__ import annotations

import httpx

from app.config import get_config
from app.errors import ServiceUnavailableError, UpstreamError

CHAT_TIMEOUT_SECONDS = 120.0


def chat_completions(
    messages: list[dict[str, str]],
    *,
    model: str | None = None,
    api_key: str | None = None,
) -> str:
    """Return assistant text from ``/v1/chat/completions``."""
    config = get_config()
    effective_key = (api_key or "").strip() or config.ollama_api_key
    if not effective_key:
        raise ServiceUnavailableError(
            "OLLAMA_API_KEY is not configured. Set it in the environment to use Ollama Cloud."
        )
    model_name = model or config.ollama_model
    url = f"{config.ollama_base_url.rstrip('/')}/chat/completions"
    payload = {
        "model": model_name,
        "messages": messages,
        "stream": False,
    }
    headers = {"Authorization": f"Bearer {effective_key}"}
    try:
        with httpx.Client(timeout=CHAT_TIMEOUT_SECONDS) as client:
            response = client.post(url, json=payload, headers=headers)
    except httpx.RequestError as exc:
        raise UpstreamError("Ollama Cloud request failed.") from exc
    if response.status_code >= 400:
        raise UpstreamError(
            f"Ollama Cloud returned HTTP {response.status_code}. Check model and API key."
        )
    try:
        data = response.json()
        choices = data["choices"]
        content = choices[0]["message"]["content"]
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise UpstreamError("Ollama Cloud returned an unexpected response.") from exc
    if not isinstance(content, str) or not content.strip():
        raise UpstreamError("Ollama Cloud returned empty summary text.")
    return content.strip()