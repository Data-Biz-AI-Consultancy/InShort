"""Queue, workspace actions, and article chat."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_session
from app.errors import ConfigError, NotFoundError, UpstreamError
from app.models import Preference
from app.reading import (
    add_message,
    article_detail,
    generate_draft,
    list_articles,
    list_messages,
    patch_article,
    put_note,
    save_notion,
    summarize_article,
    update_draft,
)

router = APIRouter(prefix="/api/articles", tags=["articles"])


class ArticlePatch(BaseModel):
    opened: bool | None = None
    skipped: bool | None = None
    save_worthy: bool | None = None
    share_worthy: bool | None = None
    preference: Preference | None = None


class NoteIn(BaseModel):
    body: str


class MessageIn(BaseModel):
    content: str


class DraftIn(BaseModel):
    body: str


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


@router.post("/{article_id}/summarize")
def summarize(article_id: int, session: Session = Depends(get_session)) -> dict:
    return _call(lambda: summarize_article(session, article_id))


@router.put("/{article_id}/notes")
def notes(
    article_id: int,
    payload: NoteIn,
    session: Session = Depends(get_session),
) -> dict:
    return _call(lambda: put_note(session, article_id, payload.body))


@router.get("/{article_id}/messages")
def messages(article_id: int, session: Session = Depends(get_session)) -> list[dict]:
    return _call(lambda: list_messages(session, article_id))


@router.post("/{article_id}/messages")
def post_message(
    article_id: int,
    payload: MessageIn,
    session: Session = Depends(get_session),
) -> dict:
    return _call(lambda: add_message(session, article_id, payload.content))


@router.post("/{article_id}/draft")
def draft(article_id: int, session: Session = Depends(get_session)) -> dict:
    return _call(lambda: generate_draft(session, article_id))


@router.put("/{article_id}/draft")
def put_draft(
    article_id: int,
    payload: DraftIn,
    session: Session = Depends(get_session),
) -> dict:
    return _call(lambda: update_draft(session, article_id, payload.body))


@router.post("/{article_id}/notion")
def notion(article_id: int, session: Session = Depends(get_session)):
    saved = _call(lambda: save_notion(session, article_id))
    if saved["status"] != "success":
        return JSONResponse(status_code=502, content=saved)
    return saved


def _call(fn):
    try:
        return fn()
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ConfigError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except UpstreamError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
