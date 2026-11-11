"""RSS refresh and manual URL capture."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_session
from app.ingest import ingest_url, refresh_sources
from app.reading import article_detail

router = APIRouter(prefix="/api/ingest", tags=["ingest"])


class UrlIn(BaseModel):
    url: str


@router.post("/refresh")
def refresh(session: Session = Depends(get_session)) -> dict:
    return refresh_sources(session)


@router.post("/url")
def submit_url(payload: UrlIn, session: Session = Depends(get_session)) -> dict:
    try:
        article, created = ingest_url(session, payload.url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    detail = article_detail(session, article.id)
    detail["created"] = created
    return detail
