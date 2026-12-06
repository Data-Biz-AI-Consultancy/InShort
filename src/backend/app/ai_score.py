"""Dormant Hermes-side scoring hook (no live LLM calls).

Intended later backend: Ollama Cloud OpenAI-compatible chat API using optional
``OLLAMA_API_KEY``, ``OLLAMA_BASE_URL``, and ``OLLAMA_MODEL`` from config.
Ingest and refresh do not call this module.
"""

from __future__ import annotations

from app.config import get_config


def score_article(*, title: str, extracted_text: str, source_name: str | None) -> float | None:
    """Return a 0..1 relevance score, or None when scoring is disabled."""
    config = get_config()
    if not config.ollama_api_key:
        return None
    _ = (title, extracted_text, source_name, config.ollama_base_url, config.ollama_model)
    return None