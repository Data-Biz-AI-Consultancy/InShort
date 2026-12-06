"""Mint, list, and soft-revoke hashed agent API keys."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import NotFoundError
from app.models import ApiKey

PREFIX_LEN = 8


def hash_api_token(plaintext: str) -> str:
    return hashlib.sha256(plaintext.encode("utf-8")).hexdigest()


def api_key_public(row: ApiKey) -> dict:
    return {
        "id": row.id,
        "name": row.name,
        "prefix": row.prefix,
        "created_at": row.created_at,
        "revoked_at": row.revoked_at,
    }


def list_api_keys(session: Session) -> list[dict]:
    rows = session.scalars(select(ApiKey).order_by(ApiKey.created_at.desc())).all()
    return [api_key_public(row) for row in rows]


def has_active_api_keys(session: Session) -> bool:
    return (
        session.scalar(select(ApiKey.id).where(ApiKey.revoked_at.is_(None)).limit(1))
        is not None
    )


def create_api_key(session: Session, *, name: str | None = None) -> dict:
    """Mint a key and drop any previously active keys (single active)."""
    label = (name or "").strip() or "agent"
    for prior in session.scalars(
        select(ApiKey).where(ApiKey.revoked_at.is_(None))
    ).all():
        session.delete(prior)
    plaintext = secrets.token_urlsafe(32)
    row = ApiKey(
        name=label,
        prefix=plaintext[:PREFIX_LEN],
        key_hash=hash_api_token(plaintext),
    )
    session.add(row)
    session.commit()
    session.refresh(row)
    out = api_key_public(row)
    out["token"] = plaintext
    return out


def revoke_api_key(session: Session, key_id: int) -> None:
    """Soft-revoke: keep the row for history; hash stops matching auth."""
    row = session.get(ApiKey, key_id)
    if row is None:
        raise NotFoundError(f"API key {key_id} not found.")
    if row.revoked_at is None:
        row.revoked_at = datetime.now(timezone.utc)
        session.commit()


def delete_api_key(session: Session, key_id: int) -> None:
    """Permanently remove a key row (active or revoked)."""
    row = session.get(ApiKey, key_id)
    if row is None:
        raise NotFoundError(f"API key {key_id} not found.")
    session.delete(row)
    session.commit()


def rotate_api_key(session: Session, key_id: int) -> dict:
    """Replace the secret for an active key; return plaintext once. Same id/name."""
    row = session.get(ApiKey, key_id)
    if row is None or row.revoked_at is not None:
        raise NotFoundError(f"API key {key_id} not found.")
    plaintext = secrets.token_urlsafe(32)
    row.prefix = plaintext[:PREFIX_LEN]
    row.key_hash = hash_api_token(plaintext)
    session.commit()
    session.refresh(row)
    out = api_key_public(row)
    out["token"] = plaintext
    return out


def minted_key_matches(session: Session, plaintext: str) -> bool:
    """True when plaintext hashes to a non-revoked api_keys row."""
    provided_hash = hash_api_token(plaintext)
    rows = session.scalars(
        select(ApiKey.key_hash).where(ApiKey.revoked_at.is_(None))
    ).all()
    for stored in rows:
        if hmac.compare_digest(provided_hash, stored):
            return True
    return False
