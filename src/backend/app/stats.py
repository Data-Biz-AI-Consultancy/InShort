"""Vault analytics: preference signal by source."""

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models import Article, Preference, Source


def vault_stats(session: Session) -> dict:
    """Aggregate preference flags globally and per source."""
    total = int(session.scalar(select(func.count()).select_from(Article)) or 0)
    useful_count = int(
        session.scalar(
            select(func.count()).select_from(Article).where(
                Article.preference == Preference.useful
            )
        )
        or 0
    )
    not_useful_count = int(
        session.scalar(
            select(func.count()).select_from(Article).where(
                Article.preference == Preference.not_useful
            )
        )
        or 0
    )
    useful_pct = round((useful_count / total) * 100, 2) if total else 0.0
    not_useful_pct = round((not_useful_count / total) * 100, 2) if total else 0.0

    useful_sum = func.coalesce(
        func.sum(case((Article.preference == Preference.useful, 1), else_=0)),
        0,
    )
    not_useful_sum = func.coalesce(
        func.sum(case((Article.preference == Preference.not_useful, 1), else_=0)),
        0,
    )
    rows = session.execute(
        select(
            Article.source_id,
            Source.name,
            func.count(Article.id),
            useful_sum,
            not_useful_sum,
        )
        .outerjoin(Source, Article.source_id == Source.id)
        .group_by(Article.source_id, Source.name)
        .order_by(Article.source_id.nulls_last(), Source.name)
    ).all()

    sources = []
    for source_id, name, total_articles, useful, not_useful in rows:
        total_articles = int(total_articles or 0)
        useful = int(useful or 0)
        not_useful = int(not_useful or 0)
        signal_ratio = (
            round(useful / total_articles, 4) if total_articles else 0.0
        )
        sources.append(
            {
                "source_id": source_id,
                "name": name,
                "total_articles": total_articles,
                "useful_count": useful,
                "not_useful_count": not_useful,
                "signal_ratio": signal_ratio,
            }
        )

    return {
        "total_articles": total,
        "useful_pct": useful_pct,
        "not_useful_pct": not_useful_pct,
        "sources": sources,
    }
