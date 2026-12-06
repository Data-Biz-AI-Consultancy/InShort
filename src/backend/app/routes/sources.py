"""Source list for agent poll loops."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_session
from app.ingest import list_sources

router = APIRouter(prefix="/api/sources", tags=["sources"])


@router.get("")
def get_sources(session: Session = Depends(get_session)) -> list[dict]:
    return list_sources(session)
