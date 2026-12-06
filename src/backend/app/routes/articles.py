"""Article queue and triage."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_session
from app.errors import ConfigError, NotFoundError
from app.models import Preference
from app.reading import article_detail, list_articles, patch_article

router = APIRouter(prefix="/api/articles", tags=["articles"])


class ArticlePatch(BaseModel):
    opened: bool | None = None
    skipped: bool | None = None
    save_worthy: bool | None = None
    share_worthy: bool | None = None
    preference: Preference | None = None


@router.get("")
def get_articles(
    preference: Literal["useful", "not_useful", "none"] | None = Query(default=None),
    session: Session = Depends(get_session),
) -> list[dict]:
    return _call(lambda: list_articles(session, preference=preference))


@router.get("/{article_id}")
def get_article(article_id: int, session: Session = Depends(get_session)) -> dict:
    return _call(lambda: article_detail(session, article_id))


@router.patch("/{article_id}")
def patch_flags(
    article_id: int,
    payload: ArticlePatch,
    session: Session = Depends(get_session),
) -> dict:
    fields = payload.model_dump(exclude_unset=True)
    return _call(lambda: patch_article(session, article_id, fields))


def _call(fn):
    try:
        return fn()
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ConfigError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
