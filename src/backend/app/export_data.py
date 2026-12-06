"""JSON export for sources and articles."""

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


def assemble_export(*, sources: list, articles: list) -> dict:
    return {
        "sources": list(sources),
        "articles": list(articles),
    }
