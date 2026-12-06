"""Agent API key mint / list / soft-revoke."""

from fastapi import APIRouter, Body, Depends, HTTPException, Path
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api_keys import (
    create_api_key,
    delete_api_key,
    list_api_keys,
    revoke_api_key,
    rotate_api_key,
)
from app.db import get_session
from app.errors import NotFoundError

router = APIRouter(prefix="/api/api-keys", tags=["api-keys"])


class ApiKeyCreate(BaseModel):
    """Optional label for a newly minted agent Bearer token."""

    name: str | None = Field(
        default=None,
        description="Display label (default `agent`).",
        examples=["hermes"],
    )


@router.get(
    "",
    summary="List API keys",
    description=(
        "Returns minted keys (active and revoked). "
        "Never includes plaintext tokens — only `prefix` for reference."
    ),
)
def get_api_keys(session: Session = Depends(get_session)) -> list[dict]:
    return list_api_keys(session)


@router.post(
    "",
    status_code=201,
    summary="Mint API key",
    description=(
        "Generate a new Bearer token. The full `token` appears **only** in this "
        "response; subsequent list/get responses expose `prefix` only."
    ),
)
def post_api_key(
    payload: ApiKeyCreate = Body(default_factory=ApiKeyCreate),
    session: Session = Depends(get_session),
) -> dict:
    return create_api_key(session, name=payload.name)


@router.post(
    "/{key_id}/rotate",
    summary="Rotate API key",
    description=(
        "Issue a new Bearer secret for an active key (same `id` / `name`). "
        "The previous token stops matching immediately. Full `token` appears "
        "**only** in this response."
    ),
    responses={
        200: {"description": "Rotated; plaintext `token` once."},
        404: {"description": "API key not found or already revoked."},
    },
)
def post_rotate_api_key(
    key_id: int = Path(description="API key id from GET /api/api-keys."),
    session: Session = Depends(get_session),
) -> dict:
    try:
        return rotate_api_key(session, key_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post(
    "/{key_id}/revoke",
    status_code=204,
    summary="Revoke API key",
    description="Soft-revoke: sets `revoked_at`. Revoked hashes stop matching auth.",
    responses={
        204: {"description": "Revoked (or already revoked)."},
        404: {"description": "API key not found."},
    },
)
def post_revoke_api_key(
    key_id: int = Path(description="API key id from GET /api/api-keys."),
    session: Session = Depends(get_session),
) -> None:
    try:
        revoke_api_key(session, key_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.delete(
    "/{key_id}",
    status_code=204,
    summary="Delete API key",
    description="Permanently delete the key row (active or revoked).",
    responses={
        204: {"description": "Deleted."},
        404: {"description": "API key not found."},
    },
)
def delete_api_key_route(
    key_id: int = Path(description="API key id from GET /api/api-keys."),
    session: Session = Depends(get_session),
) -> None:
    try:
        delete_api_key(session, key_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
