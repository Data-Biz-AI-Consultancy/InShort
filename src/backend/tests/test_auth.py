"""Bearer token gate for /api/* when API_TOKEN is set."""

from unittest.mock import MagicMock

from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.api_keys import hash_api_token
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
        require_api_token(creds, config, session=None)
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


def test_minted_key_accepted_when_env_mismatches():
    config = AppConfig(database_url="postgresql+psycopg://x", api_token="env-secret")
    plaintext = "minted-agent-token-value-xxxxxx"
    session = MagicMock()
    session.scalars.return_value.all.return_value = [hash_api_token(plaintext)]
    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=plaintext)
    require_api_token(creds, config, session=session)


def test_revoked_minted_key_rejected():
    config = AppConfig(database_url="postgresql+psycopg://x", api_token="env-secret")
    plaintext = "revoked-agent-token-value-xxxx"
    session = MagicMock()
    # Query filters revoked_at IS NULL → empty active hashes.
    session.scalars.return_value.all.return_value = []
    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=plaintext)
    try:
        require_api_token(creds, config, session=session)
        assert False, "expected 401"
    except HTTPException as exc:
        assert exc.status_code == 401


def test_unknown_minted_key_rejected_with_session():
    config = AppConfig(database_url="postgresql+psycopg://x", api_token="env-secret")
    session = MagicMock()
    session.scalars.return_value.all.return_value = [hash_api_token("other-key")]
    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="not-a-key")
    try:
        require_api_token(creds, config, session=session)
        assert False, "expected 401"
    except HTTPException as exc:
        assert exc.status_code == 401
