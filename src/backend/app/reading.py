"""Article list and triage for the agent API."""

from datetime import datetime, timezone

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from app.errors import ConfigError, NotFoundError
from app.models import (
    Article,
    Preference,
    Source,
)
from app.rank import article_rank_score, priority_rank, source_quality_subquery
from app.serialize import article_detail_item, article_list_item

TRIAGE_LIMIT_DEFAULT = 20
TRIAGE_LIMIT_MAX = 100


def _escape_ilike(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _articles_query(
    *,
    preference: str | None = None,
    source_id: int | None = None,
    q: str | None = None,
):
    quality_sq = source_quality_subquery()
    rank_score = article_rank_score(quality_sq)
    source_quality = quality_sq.c.source_quality
    query = (
        select(Article, Source, rank_score.label("rank_score"), source_quality)
        .outerjoin(Source, Article.source_id == Source.id)
        .outerjoin(quality_sq, Article.source_id == quality_sq.c.source_id)
        .order_by(
            priority_rank(),
            rank_score.desc(),
            Article.published_at.desc().nulls_last(),
            Article.id.desc(),
        )
    )
    if preference == "none":
        query = query.where(Article.preference.is_(None))
    elif preference in {member.value for member in Preference}:
        query = query.where(Article.preference == Preference(preference))
    elif preference is not None:
        raise ConfigError("preference must be useful, gold, not_useful, or none.")
    if source_id is not None:
        query = query.where(Article.source_id == source_id)
    if q is not None:
        pattern = f"%{_escape_ilike(q)}%"
        query = query.where(
            or_(
                Article.title.ilike(pattern, escape="\\"),
                Article.extracted_text.ilike(pattern, escape="\\"),
            )
        )
    return query


def _serialize_row(article, source, rank_score, source_quality) -> dict:
    return article_list_item(article, source, rank_score=rank_score, source_quality=source_quality)


def _serialize_detail_row(article, source, rank_score, source_quality) -> dict:
    return article_detail_item(
        article,
        source,
        rank_score=rank_score,
        source_quality=source_quality,
    )


def list_articles(
    session: Session,
    *,
    preference: str | None = None,
    source_id: int | None = None,
    q: str | None = None,
) -> list[dict]:
    query = _articles_query(preference=preference, source_id=source_id, q=q)
    pairs = session.execute(query).all()
    return [_serialize_row(*row) for row in pairs]


def list_triage_articles(
    session: Session,
    *,
    source_id: int | None = None,
    q: str | None = None,
    limit: int = TRIAGE_LIMIT_DEFAULT,
    offset: int = 0,
) -> list[dict]:
    """Unrated articles with full text for a one-request triage read."""
    if limit < 1 or limit > TRIAGE_LIMIT_MAX:
        raise ConfigError(f"limit must be between 1 and {TRIAGE_LIMIT_MAX}.")
    if offset < 0:
        raise ConfigError("offset must be >= 0.")
    query = (
        _articles_query(preference="none", source_id=source_id, q=q)
        .limit(limit)
        .offset(offset)
    )
    pairs = session.execute(query).all()
    return [_serialize_detail_row(*row) for row in pairs]


def article_detail(session: Session, article_id: int) -> dict:
    article = require_article(session, article_id)
    source = session.get(Source, article.source_id) if article.source_id else None
    quality_sq = source_quality_subquery()
    rank_score = article_rank_score(quality_sq)
    row = session.execute(
        select(Article, Source, rank_score.label("rank_score"), quality_sq.c.source_quality)
        .outerjoin(Source, Article.source_id == Source.id)
        .outerjoin(quality_sq, Article.source_id == quality_sq.c.source_id)
        .where(Article.id == article_id)
    ).one()
    return _serialize_detail_row(*row)


def _validate_ai_score(value) -> float | None:
    if value is None:
        return None
    if not isinstance(value, (int, float)):
        raise ConfigError("ai_score must be a number between 0 and 1, or null.")
    score = float(value)
    if score < 0 or score > 1:
        raise ConfigError("ai_score must be between 0 and 1.")
    return score


def patch_article(session: Session, article_id: int, fields: dict) -> dict:
    article = require_article(session, article_id)
    for name in ("opened", "skipped", "save_worthy", "share_worthy"):
        if name in fields:
            setattr(article, name, fields[name])
    if "preference" in fields:
        value = fields["preference"]
        if value is None:
            article.preference = None
            article.preference_at = None
        else:
            if isinstance(value, Preference):
                article.preference = value
            elif value in {member.value for member in Preference}:
                article.preference = Preference(value)
            else:
                raise ConfigError(
                    "preference must be useful, gold, not_useful, or null."
                )
            article.preference_at = datetime.now(timezone.utc)
    if "ai_score" in fields:
        score = _validate_ai_score(fields["ai_score"])
        if score is None:
            article.ai_score = None
            article.ai_scored_at = None
        else:
            article.ai_score = score
            article.ai_scored_at = datetime.now(timezone.utc)
    session.commit()
    return article_detail(session, article.id)


def bulk_set_preference(session: Session, ids: list[int], preference: Preference) -> int:
    if not ids:
        raise ConfigError("ids must not be empty.")
    if len(ids) > 500:
        raise ConfigError("ids must contain at most 500 items.")
    if isinstance(preference, str):
        if preference not in {member.value for member in Preference}:
            raise ConfigError("preference must be useful, gold, or not_useful.")
        preference = Preference(preference)
    now = datetime.now(timezone.utc)
    result = session.execute(
        update(Article)
        .where(Article.id.in_(ids))
        .values(preference=preference, preference_at=now)
    )
    session.commit()
    return int(result.rowcount or 0)


def delete_article(session: Session, article_id: int) -> None:
    article = require_article(session, article_id)
    session.delete(article)
    session.commit()


def require_article(session: Session, article_id: int) -> Article:
    article = session.get(Article, article_id)
    if article is None:
        raise NotFoundError("Article not found.")
    return article