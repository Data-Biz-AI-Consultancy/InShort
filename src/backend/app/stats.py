"""Vault analytics: preference signal by source."""

from sqlalchemy import Float, case, func, select
from sqlalchemy.orm import Session

from app.models import Article, Preference, Source
from app.rank import DEFAULT_SOURCE_QUALITY


def vault_stats(session: Session) -> dict:
    """Aggregate preference flags globally and per source."""
    total = int(session.scalar(select(func.count()).select_from(Article)) or 0)
    signal_count = int(
        session.scalar(
            select(func.count()).select_from(Article).where(
                Article.preference == Preference.signal
            )
        )
        or 0
    )
    noise_count = int(
        session.scalar(
            select(func.count()).select_from(Article).where(
                Article.preference == Preference.noise
            )
        )
        or 0
    )
    gold_count = int(
        session.scalar(
            select(func.count()).select_from(Article).where(
                Article.preference == Preference.gold
            )
        )
        or 0
    )
    signal_pct = round((signal_count / total) * 100, 2) if total else 0.0
    noise_pct = round((noise_count / total) * 100, 2) if total else 0.0
    gold_pct = round((gold_count / total) * 100, 2) if total else 0.0

    signal_sum = func.coalesce(
        func.sum(case((Article.preference == Preference.signal, 1), else_=0)),
        0,
    )
    noise_sum = func.coalesce(
        func.sum(case((Article.preference == Preference.noise, 1), else_=0)),
        0,
    )
    gold_sum = func.coalesce(
        func.sum(case((Article.preference == Preference.gold, 1), else_=0)),
        0,
    )
    rated_sum = func.coalesce(
        func.sum(case((Article.preference.isnot(None), 1), else_=0)),
        0,
    )
    weight_sum = func.coalesce(
        func.sum(
            case(
                (Article.preference == Preference.gold, 2),
                (Article.preference == Preference.signal, 1),
                (Article.preference == Preference.noise, 0),
                else_=None,
            )
        ),
        0,
    )
    quality_expr = case(
        (rated_sum > 0, (weight_sum.cast(Float) / rated_sum.cast(Float))),
        else_=DEFAULT_SOURCE_QUALITY,
    )
    rows = session.execute(
        select(
            Article.source_id,
            Source.name,
            func.count(Article.id),
            signal_sum,
            noise_sum,
            gold_sum,
            rated_sum,
            weight_sum,
            quality_expr.label("quality"),
        )
        .outerjoin(Source, Article.source_id == Source.id)
        .group_by(Article.source_id, Source.name)
        .order_by(Article.source_id.nulls_last(), Source.name)
    ).all()

    sources = []
    for (
        source_id,
        name,
        total_articles,
        signal,
        noise,
        gold,
        rated,
        _weight,
        quality,
    ) in rows:
        total_articles = int(total_articles or 0)
        signal = int(signal or 0)
        noise = int(noise or 0)
        gold = int(gold or 0)
        rated = int(rated or 0)
        quality_val = (
            round(float(quality), 4)
            if rated > 0
            else DEFAULT_SOURCE_QUALITY
        )
        signal_ratio = quality_val
        sources.append(
            {
                "source_id": source_id,
                "name": name,
                "total_articles": total_articles,
                "signal_count": signal,
                "noise_count": noise,
                "gold_count": gold,
                "signal_ratio": signal_ratio,
                "quality": quality_val,
            }
        )

    return {
        "total_articles": total,
        "signal_pct": signal_pct,
        "noise_pct": noise_pct,
        "gold_count": gold_count,
        "gold_pct": gold_pct,
        "sources": sources,
    }