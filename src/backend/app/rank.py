"""Queue ranking: preference-derived source quality and article sort keys."""

from sqlalchemy import Float, case, func, literal, select
from sqlalchemy.sql.selectable import Subquery

from app.models import Article, Preference, Source, SourcePriority

DEFAULT_SOURCE_QUALITY = 0.5

PREFERENCE_WEIGHT = case(
    (Article.preference == Preference.gold, 2),
    (Article.preference == Preference.useful, 1),
    (Article.preference == Preference.not_useful, 0),
)


def preference_weight_value(preference: Preference | None) -> int | None:
    """Python mirror of PREFERENCE_WEIGHT for unit tests."""
    if preference is None:
        return None
    return {Preference.gold: 2, Preference.useful: 1, Preference.not_useful: 0}[
        preference
    ]


def compute_source_quality(weights: list[int]) -> float:
    """weighted_sum / rated_count when rated_count > 0 else DEFAULT_SOURCE_QUALITY."""
    if not weights:
        return DEFAULT_SOURCE_QUALITY
    return sum(weights) / len(weights)


def source_quality_subquery() -> Subquery:
    rated_count = func.sum(case((Article.preference.isnot(None), 1), else_=0))
    weighted_sum = func.sum(
        case(
            (Article.preference == Preference.gold, 2),
            (Article.preference == Preference.useful, 1),
            (Article.preference == Preference.not_useful, 0),
            else_=None,
        )
    )
    quality = weighted_sum.cast(Float) / func.nullif(rated_count, 0)
    return (
        select(
            Article.source_id.label("source_id"),
            quality.label("source_quality"),
        )
        .where(Article.source_id.isnot(None))
        .group_by(Article.source_id)
        .having(rated_count > 0)
    ).subquery("source_quality")


def article_rank_score(source_quality_sq: Subquery):
    """Sort key: Hermes ai_score when set, else source quality, else default."""
    source_q = func.coalesce(
        source_quality_sq.c.source_quality,
        literal(DEFAULT_SOURCE_QUALITY),
    )
    return func.coalesce(Article.ai_score, source_q, literal(DEFAULT_SOURCE_QUALITY))


def priority_rank():
    return case((Source.priority == SourcePriority.high, 0), else_=1)