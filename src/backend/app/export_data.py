"""JSON export. Source text, AI text, and user text stay on their own rows."""

from datetime import datetime

def enum_value(value):
    if value is None:
        return None
    return getattr(value, "value", value)


def _iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.isoformat()


def _read(row, field: str):
    if isinstance(row, dict):
        return row.get(field)
    return getattr(row, field)


def source_row(source) -> dict:
    return {
        "id": _read(source, "id"),
        "name": _read(source, "name"),
        "feed_url": _read(source, "feed_url"),
        "priority": enum_value(_read(source, "priority")),
        "enabled": _read(source, "enabled"),
        "ingest_status": enum_value(_read(source, "ingest_status")),
        "last_fetch_at": _iso(_read(source, "last_fetch_at")),
        "freshness_note": _read(source, "freshness_note"),
    }


def article_row(article) -> dict:
    return {
        "id": _read(article, "id"),
        "source_id": _read(article, "source_id"),
        "canonical_url": _read(article, "canonical_url"),
        "title": _read(article, "title"),
        "author": _read(article, "author"),
        "published_at": _iso(_read(article, "published_at")),
        "extracted_text": _read(article, "extracted_text"),
        "capture_status": enum_value(_read(article, "capture_status")),
        "capture_note": _read(article, "capture_note"),
        "opened": _read(article, "opened"),
        "skipped": _read(article, "skipped"),
        "save_worthy": _read(article, "save_worthy"),
        "share_worthy": _read(article, "share_worthy"),
        "preference": enum_value(_read(article, "preference")),
        "preference_at": _iso(_read(article, "preference_at")),
    }


def text_row(record) -> dict:
    return {
        "id": _read(record, "id"),
        "article_id": _read(record, "article_id"),
        "body": _read(record, "body"),
        "origin": enum_value(_read(record, "origin")),
        "created_at": _iso(_read(record, "created_at")),
    }


def draft_row(draft) -> dict:
    row = text_row(draft)
    row["updated_at"] = _iso(_read(draft, "updated_at"))
    return row


def notion_row(save) -> dict:
    return {
        "id": _read(save, "id"),
        "article_id": _read(save, "article_id"),
        "body": _read(save, "body"),
        "origin": enum_value(_read(save, "origin")),
        "status": enum_value(_read(save, "status")),
        "notion_url": _read(save, "notion_url"),
        "error_message": _read(save, "error_message"),
        "created_at": _iso(_read(save, "created_at")),
    }


def assemble_export(
    *,
    sources: list,
    articles: list,
    summaries: list,
    notes: list,
    messages: list,
    drafts: list,
    notion_saves: list,
) -> dict:
    return {
        "sources": list(sources),
        "articles": list(articles),
        "summaries": list(summaries),
        "notes": list(notes),
        "messages": list(messages),
        "drafts": list(drafts),
        "notion_saves": list(notion_saves),
    }
