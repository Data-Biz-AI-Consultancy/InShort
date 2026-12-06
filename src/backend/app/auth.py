"""Single shared Bearer token for the private agent API."""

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
        return
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Authorization Bearer token required.")
    if credentials.credentials != token:
        raise HTTPException(status_code=401, detail="Invalid API token.")
