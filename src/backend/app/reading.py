"""Article queue and triage for the agent API."""

from datetime import datetime, timezone

from sqlalchemy import case, select
from sqlalchemy.orm import Session

from app.errors import ConfigError, NotFoundError
from app.models import (
    Article,
    Preference,
    Source,
    SourcePriority,
)
from app.serialize import article_list_item


def list_articles(session: Session, preference: str | None = None) -> list[dict]:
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


def delete_article(session: Session, article_id: int) -> None:
    article = require_article(session, article_id)
    session.delete(article)
    session.commit()


def require_article(session: Session, article_id: int) -> Article:
    article = session.get(Article, article_id)
    if article is None:
        raise NotFoundError("Article not found.")
    return article

