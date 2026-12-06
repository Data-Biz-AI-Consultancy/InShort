"""High-level vault overview for agents and the Overview UI."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Article, Preference, Source
from app.source_kind import kind_counts

# Unrated articles older than this are Stale (not a preference enum value).
STALE_AFTER_DAYS = 14


def stale_cutoff(now: datetime | None = None) -> datetime:
    moment = now or datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment - timedelta(days=STALE_AFTER_DAYS)


def vault_overview(session: Session, *, now: datetime | None = None) -> dict:
    """Sources, publisher kinds, review backlog, and global preference KPIs."""
    cutoff = stale_cutoff(now)
    sources_total = int(session.scalar(select(func.count()).select_from(Source)) or 0)
    sources_enabled = int(
        session.scalar(
            select(func.count()).select_from(Source).where(Source.enabled.is_(True))
        )
        or 0
    )
    feed_urls = list(session.scalars(select(Source.feed_url)).all())
    total_articles = int(session.scalar(select(func.count()).select_from(Article)) or 0)
    to_review = int(
        session.scalar(
            select(func.count())
            .select_from(Article)
            .where(
                Article.preference.is_(None),
                Article.created_at >= cutoff,
            )
        )
        or 0
    )
    stale_count = int(
        session.scalar(
            select(func.count())
            .select_from(Article)
            .where(
                Article.preference.is_(None),
                Article.created_at < cutoff,
            )
        )
        or 0
    )
    processed_count = int(
        session.scalar(
            select(func.count())
            .select_from(Article)
            .where(Article.preference.isnot(None))
        )
        or 0
    )
    read_count = int(
        session.scalar(
            select(func.count()).select_from(Article).where(Article.opened.is_(True))
        )
        or 0
    )
    signal_count = int(
        session.scalar(
            select(func.count())
            .select_from(Article)
            .where(Article.preference == Preference.signal)
        )
        or 0
    )
    noise_count = int(
        session.scalar(
            select(func.count())
            .select_from(Article)
            .where(Article.preference == Preference.noise)
        )
        or 0
    )
    gold_count = int(
        session.scalar(
            select(func.count())
            .select_from(Article)
            .where(Article.preference == Preference.gold)
        )
        or 0
    )
    signal_pct = round((signal_count / total_articles) * 100, 2) if total_articles else 0.0
    noise_pct = round((noise_count / total_articles) * 100, 2) if total_articles else 0.0
    gold_pct = round((gold_count / total_articles) * 100, 2) if total_articles else 0.0
    stale_pct = round((stale_count / total_articles) * 100, 2) if total_articles else 0.0
    processed_pct = (
        round((processed_count / total_articles) * 100, 2) if total_articles else 0.0
    )
    read_pct = round((read_count / total_articles) * 100, 2) if total_articles else 0.0
    return {
        "sources_total": sources_total,
        "sources_enabled": sources_enabled,
        "source_kinds": kind_counts(feed_urls),
        "to_review": to_review,
        "stale_after_days": STALE_AFTER_DAYS,
        "total_articles": total_articles,
        "processed_count": processed_count,
        "processed_pct": processed_pct,
        "read_count": read_count,
        "read_pct": read_pct,
        "signal_count": signal_count,
        "noise_count": noise_count,
        "gold_count": gold_count,
        "stale_count": stale_count,
        "signal_pct": signal_pct,
        "noise_pct": noise_pct,
        "gold_pct": gold_pct,
        "stale_pct": stale_pct,
    }
