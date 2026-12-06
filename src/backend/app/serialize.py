"""JSON shapes for the article API."""

from datetime import datetime

from app.export_data import enum_value


def iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.isoformat()


def article_list_item(article, source, summary: str | None) -> dict:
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
        "summary": summary,
    }


def text_dict(record) -> dict:
    return {
        "id": record.id,
        "body": record.body,
        "origin": enum_value(record.origin),
        "created_at": iso(record.created_at),
    }


def draft_dict(draft) -> dict:
    row = text_dict(draft)
    row["updated_at"] = iso(draft.updated_at)
    return row


def notion_dict(save) -> dict:
    return {
        "id": save.id,
        "status": enum_value(save.status),
        "error_message": save.error_message,
        "notion_url": save.notion_url,
        "created_at": iso(save.created_at),
    }


def settings_dict(row) -> dict:
    return {
        "ollama_base_url": row.ollama_base_url,
        "ollama_api_key": row.ollama_api_key,
        "ollama_model": row.ollama_model,
        "include_instructions": row.include_instructions,
        "skip_instructions": row.skip_instructions,
        "notion_token": row.notion_token,
        "notion_database_id": row.notion_database_id,
    }
