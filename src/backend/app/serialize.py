"""JSON shapes for the article API."""

from datetime import datetime

from app.export_data import enum_value
from app.rank import DEFAULT_SOURCE_QUALITY


def iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.isoformat()


def _resolved_source_quality(source_quality) -> float:
    if source_quality is None:
        return DEFAULT_SOURCE_QUALITY
    return round(float(source_quality), 4)


def article_list_item(
    article,
    source,
    *,
    rank_score=None,
    source_quality=None,
) -> dict:
    sq = _resolved_source_quality(source_quality)
    resolved_rank = (
        round(float(rank_score), 4)
        if rank_score is not None
        else (
            getattr(article, "ai_score", None)
            if getattr(article, "ai_score", None) is not None
            else sq
        )
    )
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
        "ai_score": getattr(article, "ai_score", None),
        "ai_scored_at": iso(getattr(article, "ai_scored_at", None)),
        "source_quality": sq,
        "rank_score": resolved_rank,
    }


def article_detail_item(
    article,
    source,
    *,
    rank_score=None,
    source_quality=None,
) -> dict:
    detail = article_list_item(
        article,
        source,
        rank_score=rank_score,
        source_quality=source_quality,
    )
    detail.update(
        {
            "canonical_url": article.canonical_url,
            "author": article.author,
            "extracted_text": article.extracted_text,
        }
    )
    return detail