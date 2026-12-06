"""Bearer token gate for /api/* when API_TOKEN is set."""

from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.auth import require_api_token
from app.config import AppConfig


def test_missing_token_allows_when_unset():
    require_api_token(None, AppConfig(database_url="postgresql+psycopg://x", api_token=None))


def test_bearer_required_when_token_configured():
    config = AppConfig(database_url="postgresql+psycopg://x", api_token="secret")
    try:
        require_api_token(None, config)
        assert False, "expected 401"
    except HTTPException as exc:
        assert exc.status_code == 401


def test_matching_bearer_accepted():
    config = AppConfig(database_url="postgresql+psycopg://x", api_token="secret")
    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="secret")
    require_api_token(creds, config)


def test_wrong_length_token_rejected():
    config = AppConfig(database_url="postgresql+psycopg://x", api_token="secret")
    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="nope")
    try:
        require_api_token(creds, config)
        assert False, "expected 401"
    except HTTPException as exc:
        assert exc.status_code == 401


def test_require_api_token_fails_closed_when_missing():
    config = AppConfig(
        database_url="postgresql+psycopg://x",
        api_token=None,
        require_api_token=True,
    )
    try:
        require_api_token(None, config)
        assert False, "expected 503"
    except HTTPException as exc:
        assert exc.status_code == 503
