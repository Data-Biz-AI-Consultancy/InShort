"""High-level vault overview for agents and the Overview UI."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Article, Preference, Source

# Declared ingest surfaces. Only RSS is live today; keep planned rows so the
# Overview can show what is coming without schema changes.
INGEST_CHANNELS: tuple[dict[str, str], ...] = (
    {
        "id": "rss",
        "label": "RSS / Atom",
        "status": "active",
    },
    {
        "id": "email",
        "label": "Email",
        "status": "planned",
    },
    {
        "id": "web",
        "label": "Web capture",
        "status": "planned",
    },
)


def vault_overview(session: Session) -> dict:
    """Sources, channels, review backlog, and global preference KPIs."""
    sources_total = int(session.scalar(select(func.count()).select_from(Source)) or 0)
    sources_enabled = int(
        session.scalar(
            select(func.count()).select_from(Source).where(Source.enabled.is_(True))
        )
        or 0
    )
    total_articles = int(session.scalar(select(func.count()).select_from(Article)) or 0)
    to_review = int(
        session.scalar(
            select(func.count())
            .select_from(Article)
            .where(Article.preference.is_(None))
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
    return {
        "sources_total": sources_total,
        "sources_enabled": sources_enabled,
        "channels": [dict(channel) for channel in INGEST_CHANNELS],
        "to_review": to_review,
        "total_articles": total_articles,
        "signal_count": signal_count,
        "noise_count": noise_count,
        "gold_count": gold_count,
        "signal_pct": signal_pct,
        "noise_pct": noise_pct,
        "gold_pct": gold_pct,
    }
