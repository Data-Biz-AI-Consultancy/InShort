"""Singleton settings row. Values round-trip to the local settings form."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_session
from app.reading import require_settings
from app.serialize import settings_dict

router = APIRouter(prefix="/api", tags=["settings"])


class SettingsIn(BaseModel):
    ollama_base_url: str | None = None
    ollama_api_key: str | None = None
    ollama_model: str | None = None
    include_instructions: str | None = None
    skip_instructions: str | None = None
    notion_token: str | None = None
    notion_database_id: str | None = None


@router.get("/settings")
def get_settings(session: Session = Depends(get_session)) -> dict:
    return settings_dict(require_settings(session))


@router.put("/settings")
def put_settings(payload: SettingsIn, session: Session = Depends(get_session)) -> dict:
    row = require_settings(session)
    for key, value in payload.model_dump(exclude_unset=True).items():
        if value is None:
            continue
        setattr(row, key, value)
    session.commit()
    session.refresh(row)
    return settings_dict(row)
