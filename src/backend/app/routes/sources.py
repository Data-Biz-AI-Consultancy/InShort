"""Source list and agent CRUD for RSS feeds."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db import get_session
from app.errors import ConflictError, ConfigError, NotFoundError
from app.ingest import add_source, delete_source, list_sources
from app.models import SourcePriority

router = APIRouter(prefix="/api/sources", tags=["sources"])


class SourceCreate(BaseModel):
    name: str = Field(min_length=1)
    feed_url: str = Field(min_length=1)
    priority: SourcePriority = SourcePriority.normal
    enabled: bool = True


@router.get("")
def get_sources(session: Session = Depends(get_session)) -> list[dict]:
    return list_sources(session)


@router.post("", status_code=201)
def create_source(payload: SourceCreate, session: Session = Depends(get_session)) -> dict:
    try:
        return add_source(
            session,
            name=payload.name,
            feed_url=payload.feed_url,
            priority=payload.priority,
            enabled=payload.enabled,
        )
    except ConfigError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.delete("/{source_id}", status_code=204)
def remove_source(source_id: int, session: Session = Depends(get_session)) -> None:
    try:
        delete_source(session, source_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
