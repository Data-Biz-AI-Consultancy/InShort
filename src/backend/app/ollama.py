"""Ollama Cloud chat completions. The base URL already includes /v1."""

import httpx

from app.errors import ConfigError, UpstreamError

DEFAULT_BASE = "https://ollama.com/v1"
CHAT_TIMEOUT = 90.0


def complete_chat(
    *,
    base_url: str,
    api_key: str,
    model: str,
    messages: list[dict[str, str]],
) -> str:
    if not api_key.strip():
        raise ConfigError("Ollama API key is missing.")
    root = (base_url or DEFAULT_BASE).strip().rstrip("/") or DEFAULT_BASE
    chosen_model = model.strip() or "gemma4:31b"
    try:
        response = httpx.post(
            f"{root}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key.strip()}",
                "Content-Type": "application/json",
            },
            json={"model": chosen_model, "messages": messages},
            timeout=CHAT_TIMEOUT,
        )
    except httpx.HTTPError as exc:
        raise UpstreamError(f"Ollama request failed: {exc}") from exc
    if response.status_code >= 400:
        detail = _error_detail(response)
        raise UpstreamError(f"Ollama HTTP {response.status_code}: {detail}")
    try:
        payload = response.json()
        content = payload["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise UpstreamError("Ollama response did not include a message.") from exc
    if not isinstance(content, str) or not content.strip():
        raise UpstreamError("Ollama returned an empty message.")
    return content.strip()


def _error_detail(response: httpx.Response) -> str:
    try:
        payload = response.json()
    except ValueError:
        return response.text[:300]
    error = payload.get("error") if isinstance(payload, dict) else None
    if isinstance(error, dict):
        return str(error.get("message") or error)[:300]
    if error:
        return str(error)[:300]
    return response.text[:300]
