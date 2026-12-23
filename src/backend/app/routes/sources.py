"""Source list and agent CRUD for RSS feeds."""

from fastapi import APIRouter, Body, Depends, HTTPException, Path
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db import get_session
from app.errors import ConflictError, ConfigError, NotFoundError
from app.ingest import add_source, delete_source, list_sources, patch_source
from app.models import SourcePriority

router = APIRouter(prefix="/api/sources", tags=["sources"])


class SourceCreate(BaseModel):
    """Create an RSS/Atom source for later refresh."""

    name: str = Field(min_length=1, description="Display name.", examples=["Data Biz"])
    feed_url: str = Field(
        min_length=1,
        description="RSS/Atom feed URL (Substack: https://….substack.com/feed).",
        examples=["https://newsletter.example.com/feed"],
    )
    priority: SourcePriority = Field(
        default=SourcePriority.normal,
        description="Queue sort priority: `high` or `normal`.",
    )
    enabled: bool = Field(
        default=True,
        description="If false, refresh skips this source.",
    )


class SourcePatch(BaseModel):
    """Partial update of source metadata. ``feed_url`` cannot be changed."""

    name: str | None = Field(
        default=None,
        min_length=1,
        description="Display name.",
        examples=["Data Biz"],
    )
    priority: SourcePriority | None = Field(
        default=None,
        description="Queue sort priority: `high` or `normal`.",
    )
    enabled: bool | None = Field(
        default=None,
        description="If false, refresh skips this source.",
        examples=[True],
    )


@router.get(
    "",
    summary="List sources",
    description="Poll `ingest_status`: `pending` | `fetching` | `ready` | `failed`.",
)
def get_sources(session: Session = Depends(get_session)) -> list[dict]:
    return list_sources(session)


@router.post(
    "",
    status_code=201,
    summary="Add source",
    description="Register a new RSS feed. Duplicate `feed_url` returns 409.",
)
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


@router.patch(
    "/{source_id}",
    summary="Update source",
    description=(
        "Partial update of `name`, `priority`, and/or `enabled`. "
        "`feed_url` cannot be changed. At least one field required."
    ),
    responses={
        200: {"description": "Updated source."},
        400: {"description": "Empty patch or invalid field."},
        404: {"description": "Source not found."},
    },
)
def update_source(
    source_id: int = Path(description="Source id from GET /api/sources."),
    payload: SourcePatch = Body(
        openapi_examples={
            "rename": {
                "summary": "Rename",
                "value": {"name": "Data Biz"},
            },
            "disable": {
                "summary": "Disable",
                "value": {"enabled": False},
            },
        },
    ),
    session: Session = Depends(get_session),
) -> dict:
    fields = payload.model_dump(exclude_unset=True)
    return _call(lambda: patch_source(session, source_id, fields))


@router.delete(
    "/{source_id}",
    status_code=204,
    summary="Delete source",
    description="Removes the source. Related articles keep rows; `source_id` becomes null.",
)
def remove_source(
    source_id: int = Path(description="Source id from GET /api/sources."),
    session: Session = Depends(get_session),
) -> None:
    _call(lambda: delete_source(session, source_id))


def _call(fn):
    try:
        return fn()
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ConfigError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
