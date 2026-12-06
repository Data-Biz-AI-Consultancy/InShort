"""RSS refresh and manual URL capture."""

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_session, get_session_factory
from app.ingest import (
    ensure_seed,
    ingest_url,
    list_sources,
    mark_sources_fetching,
    refresh_sources_by_ids,
)
from app.reading import article_detail

router = APIRouter(prefix="/api/ingest", tags=["ingest"])


class UrlIn(BaseModel):
    url: str


def _run_refresh(source_ids: list[int]) -> None:
    session = get_session_factory()()
    try:
        refresh_sources_by_ids(session, source_ids)
    finally:
        session.close()


@router.post("/refresh")
def refresh(
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session),
) -> dict:
    ensure_seed(session)
    source_ids = mark_sources_fetching(session)
    background_tasks.add_task(_run_refresh, source_ids)
    return {"sources": list_sources(session)}


@router.post("/url")
def submit_url(payload: UrlIn, session: Session = Depends(get_session)) -> dict:
    try:
        article, created = ingest_url(session, payload.url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    detail = article_detail(session, article.id)
    detail["created"] = created
    return detail
