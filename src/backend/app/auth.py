"""Bearer gate: env API_TOKEN and/or non-revoked hashed api_keys rows."""

import hmac

from fastapi import Depends, HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.api_keys import minted_key_matches
from app.config import AppConfig, get_config
from app.db import get_session

_bearer = HTTPBearer(auto_error=False)


def require_api_token(
    credentials: HTTPAuthorizationCredentials | None = Security(_bearer),
    config: AppConfig = Depends(get_config),
    session: Session | None = Depends(get_session),
) -> None:
    token = (config.api_token or "").strip()
    if not token:
        if config.require_api_token:
            raise HTTPException(
                status_code=503,
                detail="API_TOKEN is not configured on the server.",
            )
        return
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Authorization Bearer token required.")
    provided = credentials.credentials.encode("utf-8")
    expected = token.encode("utf-8")
    if len(provided) == len(expected) and hmac.compare_digest(provided, expected):
        return
    if session is not None and minted_key_matches(session, credentials.credentials):
        return
    raise HTTPException(status_code=401, detail="Invalid API token.")
