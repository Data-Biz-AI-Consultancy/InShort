"""Bearer gate: env API_TOKEN and/or non-revoked hashed api_keys rows."""

import hmac

from fastapi import Depends, HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.api_keys import has_active_api_keys, minted_key_matches
from app.config import AppConfig, get_config
from app.db import get_session

_bearer = HTTPBearer(auto_error=False)


def require_api_token(
    credentials: HTTPAuthorizationCredentials | None = Security(_bearer),
    config: AppConfig = Depends(get_config),
    session: Session | None = Depends(get_session),
) -> None:
    env_token = (config.api_token or "").strip()
    provided: str | None = None
    if credentials is not None and credentials.scheme.lower() == "bearer":
        provided = credentials.credentials

    if env_token and provided is not None:
        expected = env_token.encode("utf-8")
        got = provided.encode("utf-8")
        if len(got) == len(expected) and hmac.compare_digest(got, expected):
            return

    if provided is not None and session is not None and minted_key_matches(
        session, provided
    ):
        return

    active_minted = bool(session is not None and has_active_api_keys(session))
    if config.require_api_token and not env_token and not active_minted:
        raise HTTPException(
            status_code=503,
            detail="API_TOKEN is not configured on the server.",
        )

    # Open only when nothing is configured (local DX). Any env token or
    # active minted agent key means Bearer must match.
    auth_required = bool(env_token) or active_minted or config.require_api_token
    if not auth_required:
        return

    if provided is None:
        raise HTTPException(
            status_code=401, detail="Authorization Bearer token required."
        )
    raise HTTPException(status_code=401, detail="Invalid API token.")
