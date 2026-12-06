"""JSON export for sources and articles."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import ConfigError
from app.models import PREFERENCE_RANK, Article, Preference, Source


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


def preferences_at_or_above(min_preference: Preference) -> list[Preference]:
    min_rank = PREFERENCE_RANK[min_preference]
    return [pref for pref, rank in PREFERENCE_RANK.items() if rank >= min_rank]


def build_export(
    session: Session,
    *,
    min_preference: Preference | str | None = None,
    source_id: int | None = None,
    limit: int | None = None,
) -> dict:
    """Export sources plus filtered articles (filters AND together).

    Default (no ``min_preference``): every article whose preference is not
    ``not_useful`` (includes ``useful``, ``gold``, and unrated ``null``).
    With ``min_preference``, only that tier and above (nulls excluded).
    """
    if limit is not None and limit < 1:
        raise ConfigError("limit must be >= 1.")

    resolved_min: Preference | None = None
    if min_preference is not None:
        if isinstance(min_preference, Preference):
            resolved_min = min_preference
        elif isinstance(min_preference, str) and min_preference in {
            member.value for member in Preference
        }:
            resolved_min = Preference(min_preference)
        else:
            raise ConfigError(
                "min_preference must be not_useful, useful, or gold."
            )

    sources = session.scalars(select(Source).order_by(Source.id)).all()
    query = select(Article).order_by(
        Article.published_at.desc().nulls_last(),
        Article.id.desc(),
    )

    if resolved_min is None:
        query = query.where(Article.preference.is_distinct_from(Preference.not_useful))
    else:
        allowed = preferences_at_or_above(resolved_min)
        query = query.where(Article.preference.in_(allowed))

    if source_id is not None:
        query = query.where(Article.source_id == source_id)
    if limit is not None:
        query = query.limit(limit)

    articles = session.scalars(query).all()
    return assemble_export(
        sources=[source_row(source) for source in sources],
        articles=[article_row(article) for article in articles],
    )
