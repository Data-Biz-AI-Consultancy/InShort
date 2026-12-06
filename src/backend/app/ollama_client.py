"""Ollama Cloud OpenAI-compatible chat client."""

from __future__ import annotations

import httpx

from app.config import get_config
from app.errors import ServiceUnavailableError, UpstreamError

CHAT_TIMEOUT_SECONDS = 120.0
PROBE_TIMEOUT_SECONDS = 15.0


def _effective_api_key(api_key: str | None) -> str:
    config = get_config()
    effective_key = (api_key or "").strip() or (config.ollama_api_key or "")
    if not effective_key:
        raise ServiceUnavailableError(
            "OLLAMA_API_KEY is not configured. Set it in the environment to use Ollama Cloud."
        )
    return effective_key


def _auth_headers(api_key: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {api_key}"}


def list_models(*, api_key: str | None = None) -> list[str]:
    """Cheap credential check: ``GET /v1/models``. Returns model ids."""
    config = get_config()
    effective_key = _effective_api_key(api_key)
    url = f"{config.ollama_base_url.rstrip('/')}/models"
    try:
        with httpx.Client(timeout=PROBE_TIMEOUT_SECONDS) as client:
            response = client.get(url, headers=_auth_headers(effective_key))
    except httpx.RequestError as exc:
        raise UpstreamError("Ollama Cloud request failed.") from exc
    if response.status_code in {401, 403}:
        raise UpstreamError("Ollama Cloud rejected the API key.")
    if response.status_code >= 400:
        raise UpstreamError(
            f"Ollama Cloud returned HTTP {response.status_code}. Check model and API key."
        )
    try:
        data = response.json()
        items = data["data"]
        ids: list[str] = []
        for item in items:
            model_id = item.get("id") if isinstance(item, dict) else None
            if isinstance(model_id, str) and model_id.strip():
                ids.append(model_id.strip())
    except (KeyError, TypeError, ValueError) as exc:
        raise UpstreamError("Ollama Cloud returned an unexpected models response.") from exc
    return ids


def chat_completions(
    messages: list[dict[str, str]],
    *,
    model: str | None = None,
    api_key: str | None = None,
) -> str:
    """Return assistant text from ``/v1/chat/completions``."""
    config = get_config()
    effective_key = _effective_api_key(api_key)
    model_name = model or config.ollama_model
    url = f"{config.ollama_base_url.rstrip('/')}/chat/completions"
    payload = {
        "model": model_name,
        "messages": messages,
        "stream": False,
    }
    try:
        with httpx.Client(timeout=CHAT_TIMEOUT_SECONDS) as client:
            response = client.post(
                url, json=payload, headers=_auth_headers(effective_key)
            )
    except httpx.RequestError as exc:
        raise UpstreamError("Ollama Cloud request failed.") from exc
    if response.status_code in {401, 403}:
        raise UpstreamError("Ollama Cloud rejected the API key.")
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
