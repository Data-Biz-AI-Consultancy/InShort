"""JSON shapes for the article API."""

from datetime import datetime

from app.export_data import enum_value


def iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.isoformat()


def article_list_item(article, source) -> dict:
    return {
        "id": article.id,
        "title": article.title,
        "source_name": source.name if source else None,
        "published_at": iso(article.published_at),
        "capture_status": enum_value(article.capture_status),
        "capture_note": article.capture_note,
        "priority": enum_value(source.priority) if source else None,
        "opened": article.opened,
        "skipped": article.skipped,
        "save_worthy": article.save_worthy,
        "share_worthy": article.share_worthy,
        "preference": enum_value(article.preference),
        "preference_at": iso(article.preference_at),
    }


def article_detail_item(article, source) -> dict:
    detail = article_list_item(article, source)
    detail.update(
        {
            "canonical_url": article.canonical_url,
            "author": article.author,
            "extracted_text": article.extracted_text,
        }
    )
    return detail
