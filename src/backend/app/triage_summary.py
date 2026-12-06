"""On-demand executive summary for the unrated triage queue."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.config import get_config
from app.errors import ConfigError, ServiceUnavailableError
from app.ollama_client import chat_completions
from app.reading import list_triage_articles

TRIAGE_SUMMARY_LIMIT_DEFAULT = 20
TRIAGE_SUMMARY_LIMIT_MAX = 50
EXCERPT_MAX_CHARS = 600

_SYSTEM_PROMPT = (
    "You write concise executive briefs for a busy reader triaging an unread "
    "newsletter queue. Use only the provided titles and excerpts—do not invent "
    "facts, sources, or quotes. Cover: main themes, standouts worth opening, "
    "and what is safe to skip or bulk-mark as noise. Be direct; use short "
    "paragraphs or bullets. If the queue is thin or repetitive, say so."
)


def excerpt_text(text: str, *, max_chars: int = EXCERPT_MAX_CHARS) -> str:
    cleaned = (text or "").strip()
    if len(cleaned) <= max_chars:
        return cleaned
    trimmed = cleaned[: max_chars - 1].rstrip()
    return f"{trimmed}…"


def build_summary_messages(articles: list[dict]) -> list[dict[str, str]]:
    """Assemble chat messages from triage article dicts."""
    blocks: list[str] = []
    for article in articles:
        source = article.get("source_name") or "Manual"
        title = (article.get("title") or "").strip() or "(untitled)"
        body = excerpt_text(
            article.get("extracted_text")
            or article.get("capture_note")
            or ""
        )
        blocks.append(f"- id={article['id']} | {source} | {title}\n  {body}")
    user_content = (
        "Unread triage queue (titles and excerpts only):\n\n" + "\n\n".join(blocks)
    )
    return [
        {"role": "system", "content": _SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


def resolve_ollama_api_key(
    request_key: str | None,
    *,
    env_key: str | None,
) -> str | None:
    """Request body key wins; otherwise fall back to server env."""
    if request_key and request_key.strip():
        return request_key.strip()
    return env_key


def generate_triage_summary(
    session: Session,
    *,
    source_id: int | None = None,
    q: str | None = None,
    limit: int = TRIAGE_SUMMARY_LIMIT_DEFAULT,
    ollama_api_key: str | None = None,
) -> dict:
    if limit < 1 or limit > TRIAGE_SUMMARY_LIMIT_MAX:
        raise ConfigError(f"limit must be between 1 and {TRIAGE_SUMMARY_LIMIT_MAX}.")
    config = get_config()
    model = config.ollama_model
    articles = list_triage_articles(
        session,
        source_id=source_id,
        q=q,
        limit=limit,
        offset=0,
    )
    article_ids = [int(item["id"]) for item in articles]
    if not articles:
        return {
            "summary": "No unrated articles in the queue. Refresh feeds or adjust filters.",
            "article_ids": [],
            "model": model,
            "article_count": 0,
        }
    effective_key = resolve_ollama_api_key(
        ollama_api_key,
        env_key=config.ollama_api_key,
    )
    if not effective_key:
        raise ServiceUnavailableError(
            "OLLAMA_API_KEY is not configured. Set it to generate an executive summary."
        )
    summary = chat_completions(
        build_summary_messages(articles),
        api_key=effective_key,
    )
    return {
        "summary": summary,
        "article_ids": article_ids,
        "model": model,
        "article_count": len(articles),
    }