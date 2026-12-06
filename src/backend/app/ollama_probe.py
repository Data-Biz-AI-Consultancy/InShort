"""Validate an Ollama Cloud API key with a cheap models list call."""

from __future__ import annotations

from app.config import get_config
from app.errors import ServiceUnavailableError
from app.ollama_client import list_models
from app.triage_summary import resolve_ollama_api_key


def probe_ollama_api_key(*, ollama_api_key: str | None = None) -> dict:
    """Return ``{ok, message}`` when the key authenticates; never echo the key."""
    config = get_config()
    effective_key = resolve_ollama_api_key(
        ollama_api_key,
        env_key=config.ollama_api_key,
    )
    if not effective_key:
        raise ServiceUnavailableError(
            "OLLAMA_API_KEY is not configured. Provide ollama_api_key or set it in the environment."
        )
    models = list_models(api_key=effective_key)
    count = len(models)
    if count:
        message = f"Ollama Cloud API key works ({count} model{'s' if count != 1 else ''} visible)."
    else:
        message = "Ollama Cloud API key works."
    return {"ok": True, "message": message}
