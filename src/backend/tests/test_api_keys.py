"""Mint / list / revoke hashed agent API keys (no live Postgres)."""

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.api_keys import (
    PREFIX_LEN,
    create_api_key,
    has_active_api_keys,
    hash_api_token,
    list_api_keys,
    minted_key_matches,
    delete_api_key,
    revoke_api_key,
    rotate_api_key,
)
from app.errors import NotFoundError


def test_hash_api_token_is_sha256_hex():
    digest = hash_api_token("secret-token")
    assert len(digest) == 64
    assert digest == hash_api_token("secret-token")
    assert digest != hash_api_token("other")


def test_create_api_key_stores_hash_returns_plaintext_once():
    session = MagicMock()
    session.scalars.return_value.all.return_value = []

    def refresh(obj):
        obj.id = 3
        obj.created_at = datetime(2026, 3, 6, tzinfo=timezone.utc)
        obj.revoked_at = None

    session.refresh.side_effect = refresh
    out = create_api_key(session, name="  hermes  ")
    assert out["id"] == 3
    assert out["name"] == "hermes"
    assert "token" in out
    assert len(out["token"]) >= 32
    assert out["prefix"] == out["token"][:PREFIX_LEN]
    assert out["revoked_at"] is None
    session.add.assert_called_once()
    row = session.add.call_args.args[0]
    assert row.key_hash == hash_api_token(out["token"])
    assert row.prefix == out["prefix"]
    session.commit.assert_called_once()


def test_create_api_key_defaults_name_agent():
    session = MagicMock()
    session.scalars.return_value.all.return_value = []

    def refresh(obj):
        obj.id = 1
        obj.created_at = datetime(2026, 3, 6, tzinfo=timezone.utc)
        obj.revoked_at = None

    session.refresh.side_effect = refresh
    out = create_api_key(session, name=None)
    assert out["name"] == "agent"
    row = session.add.call_args.args[0]
    assert row.name == "agent"


def test_create_api_key_deletes_prior_active_keys():
    session = MagicMock()
    prior = SimpleNamespace(id=1, revoked_at=None)
    session.scalars.return_value.all.return_value = [prior]

    def refresh(obj):
        obj.id = 2
        obj.created_at = datetime(2026, 3, 6, tzinfo=timezone.utc)
        obj.revoked_at = None

    session.refresh.side_effect = refresh
    create_api_key(session, name="next")
    session.delete.assert_called_once_with(prior)


def test_has_active_api_keys():
    session = MagicMock()
    session.scalar.return_value = 1
    assert has_active_api_keys(session) is True
    session.scalar.return_value = None
    assert has_active_api_keys(session) is False


def test_list_api_keys_never_includes_token():
    session = MagicMock()
    row = SimpleNamespace(
        id=1,
        name="agent",
        prefix="abcdef12",
        created_at=datetime(2026, 3, 6, tzinfo=timezone.utc),
        revoked_at=None,
        key_hash="deadbeef",
    )
    session.scalars.return_value.all.return_value = [row]
    items = list_api_keys(session)
    assert items == [
        {
            "id": 1,
            "name": "agent",
            "prefix": "abcdef12",
            "created_at": row.created_at,
            "revoked_at": None,
        }
    ]
    assert "token" not in items[0]
    assert "key_hash" not in items[0]


def test_revoke_api_key_sets_revoked_at():
    session = MagicMock()
    row = SimpleNamespace(id=2, revoked_at=None)
    session.get.return_value = row
    revoke_api_key(session, 2)
    assert row.revoked_at is not None
    session.commit.assert_called_once()


def test_revoke_api_key_idempotent_when_already_revoked():
    session = MagicMock()
    already = datetime(2026, 1, 1, tzinfo=timezone.utc)
    row = SimpleNamespace(id=2, revoked_at=already)
    session.get.return_value = row
    revoke_api_key(session, 2)
    assert row.revoked_at is already
    session.commit.assert_not_called()


def test_revoke_api_key_missing():
    session = MagicMock()
    session.get.return_value = None
    with pytest.raises(NotFoundError, match="not found"):
        revoke_api_key(session, 99)


def test_delete_api_key_removes_row():
    session = MagicMock()
    row = SimpleNamespace(id=2)
    session.get.return_value = row
    delete_api_key(session, 2)
    session.delete.assert_called_once_with(row)
    session.commit.assert_called_once()


def test_delete_api_key_missing():
    session = MagicMock()
    session.get.return_value = None
    with pytest.raises(NotFoundError, match="not found"):
        delete_api_key(session, 99)


def test_rotate_api_key_replaces_secret_keeps_id_name():
    session = MagicMock()
    old_hash = hash_api_token("old-token-value")
    row = SimpleNamespace(
        id=5,
        name="Hermes",
        prefix="oldxxxxx",
        key_hash=old_hash,
        created_at=datetime(2026, 3, 6, tzinfo=timezone.utc),
        revoked_at=None,
    )
    session.get.return_value = row

    def refresh(obj):
        pass

    session.refresh.side_effect = refresh
    out = rotate_api_key(session, 5)
    assert out["id"] == 5
    assert out["name"] == "Hermes"
    assert out["token"] != "old-token-value"
    assert out["prefix"] == out["token"][:PREFIX_LEN]
    assert row.prefix == out["prefix"]
    assert row.key_hash == hash_api_token(out["token"])
    assert row.key_hash != old_hash
    session.commit.assert_called_once()


def test_rotate_api_key_missing_or_revoked():
    session = MagicMock()
    session.get.return_value = None
    with pytest.raises(NotFoundError, match="not found"):
        rotate_api_key(session, 99)

    session.get.return_value = SimpleNamespace(
        id=2,
        revoked_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )
    with pytest.raises(NotFoundError, match="not found"):
        rotate_api_key(session, 2)


def test_minted_key_matches_active_hash():
    session = MagicMock()
    plaintext = "tok_active_value_xxxxxxxxxxxxxxxx"
    session.scalars.return_value.all.return_value = [hash_api_token(plaintext)]
    assert minted_key_matches(session, plaintext) is True


def test_minted_key_rejects_unknown():
    session = MagicMock()
    session.scalars.return_value.all.return_value = [hash_api_token("other")]
    assert minted_key_matches(session, "nope") is False


def test_minted_key_ignores_revoked_via_query_filter():
    """revoked_at IS NULL is applied in the select; empty active set → miss."""
    session = MagicMock()
    session.scalars.return_value.all.return_value = []
    assert minted_key_matches(session, "revoked-plaintext") is False
