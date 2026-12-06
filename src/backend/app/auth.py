"""Single shared Bearer token for the private agent API."""

import hmac

from fastapi import Depends, HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import AppConfig, get_config

_bearer = HTTPBearer(auto_error=False)


def require_api_token(
    credentials: HTTPAuthorizationCredentials | None = Security(_bearer),
    config: AppConfig = Depends(get_config),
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
    if len(provided) != len(expected) or not hmac.compare_digest(provided, expected):
        raise HTTPException(status_code=401, detail="Invalid API token.")
