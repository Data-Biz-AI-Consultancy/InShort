"""Article list and triage for the agent API."""

from datetime import datetime, timezone

from sqlalchemy import case, or_, select, update
from sqlalchemy.orm import Session

from app.errors import ConfigError, NotFoundError
from app.models import (
    Article,
    Preference,
    Source,
    SourcePriority,
)
from app.serialize import article_list_item


def _escape_ilike(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def list_articles(
    session: Session,
    *,
    preference: str | None = None,
    source_id: int | None = None,
    q: str | None = None,
) -> list[dict]:
    rank = case((Source.priority == SourcePriority.high, 0), else_=1)
    query = (
        select(Article, Source)
        .outerjoin(Source, Article.source_id == Source.id)
        .order_by(rank, Article.published_at.desc().nulls_last(), Article.id.desc())
    )
    if preference == "none":
        query = query.where(Article.preference.is_(None))
    elif preference in {member.value for member in Preference}:
        query = query.where(Article.preference == Preference(preference))
    elif preference is not None:
        raise ConfigError("preference must be useful, not_useful, or none.")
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
    pairs = session.execute(query).all()
    return [article_list_item(article, source) for article, source in pairs]


def article_detail(session: Session, article_id: int) -> dict:
    article = require_article(session, article_id)
    source = session.get(Source, article.source_id) if article.source_id else None
    detail = article_list_item(article, source)
    detail.update(
        {
            "canonical_url": article.canonical_url,
            "author": article.author,
            "extracted_text": article.extracted_text,
        }
    )
    return detail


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
                raise ConfigError("preference must be useful, not_useful, or null.")
            article.preference_at = datetime.now(timezone.utc)
    session.commit()
    return article_detail(session, article.id)


def bulk_set_preference(session: Session, ids: list[int], preference: Preference) -> int:
    if not ids:
        raise ConfigError("ids must not be empty.")
    if len(ids) > 500:
        raise ConfigError("ids must contain at most 500 items.")
    if isinstance(preference, str):
        if preference not in {member.value for member in Preference}:
            raise ConfigError("preference must be useful or not_useful.")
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
