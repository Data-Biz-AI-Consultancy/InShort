"""RSS refresh and manual URL capture."""

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Path
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db import get_session, get_session_factory
from app.errors import ConfigError, NotFoundError
from app.ingest import (
    ensure_seed,
    ingest_url,
    list_sources,
    mark_source_fetching,
    mark_sources_fetching,
    refresh_sources_by_ids,
    source_dict,
)
from app.models import Source
from app.reading import article_detail

router = APIRouter(prefix="/api/ingest", tags=["ingest"])


class UrlIn(BaseModel):
    url: str = Field(
        description="Single article page URL (not an RSS feed).",
        examples=["https://jimmypang.substack.com/p/your-ai-strategy-has-a-documentation"],
    )


def _run_refresh(source_ids: list[int]) -> None:
    session = get_session_factory()()
    try:
        refresh_sources_by_ids(session, source_ids)
    finally:
        session.close()


@router.post(
    "/refresh",
    summary="Refresh all enabled RSS sources",
    description=(
        "Non-blocking. Marks enabled sources `fetching`, returns the sources list, "
        "and finishes in the background. Poll `GET /api/sources` until statuses are "
        "`ready` or `failed`. Use this for Substack/RSS feeds — not `POST /api/ingest/url`. "
        "Verified seed feeds are inserted only when the sources table is empty."
    ),
)
def refresh(
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session),
) -> dict:
    ensure_seed(session)
    source_ids = mark_sources_fetching(session)
    background_tasks.add_task(_run_refresh, source_ids)
    return {"sources": list_sources(session)}


@router.post(
    "/refresh/{source_id}",
    status_code=202,
    summary="Refresh one RSS source",
    description=(
        "Non-blocking selective refresh. Marks the source `fetching` and finishes "
        "in the background. Does not re-seed. Missing source → 404; disabled → 400. "
        "Poll `GET /api/sources` until `ready` or `failed`."
    ),
    responses={
        202: {"description": "Refresh started; returns that one source."},
        400: {"description": "Source is disabled."},
        404: {"description": "Source not found."},
    },
)
def refresh_one(
    background_tasks: BackgroundTasks,
    source_id: int = Path(description="Source id from GET /api/sources."),
    session: Session = Depends(get_session),
) -> dict:
    try:
        marked_id = mark_source_fetching(session, source_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ConfigError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    background_tasks.add_task(_run_refresh, [marked_id])
    source = session.get(Source, marked_id)
    return {"sources": [source_dict(source)]}


@router.post(
    "/url",
    summary="Ingest one article URL",
    description=(
        "Fetch and store a single page. Do not pass an RSS feed URL here; "
        "add a source + `POST /api/ingest/refresh` instead."
    ),
)
def submit_url(payload: UrlIn, session: Session = Depends(get_session)) -> dict:
    try:
        article, created = ingest_url(session, payload.url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    detail = article_detail(session, article.id)
    detail["created"] = created
    return detail
