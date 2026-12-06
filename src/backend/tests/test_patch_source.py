"""patch_source helper (no live Postgres)."""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.errors import ConfigError, NotFoundError
from app.ingest import patch_source
from app.models import IngestStatus, SourcePriority


def _source(**overrides):
    base = SimpleNamespace(
        id=3,
        name="Old",
        feed_url="https://example.com/feed",
        priority=SourcePriority.normal,
        enabled=True,
        ingest_status=IngestStatus.pending,
        last_fetch_at=None,
        freshness_note=None,
        updated_at=None,
    )
    for key, value in overrides.items():
        setattr(base, key, value)
    return base


def test_patch_source_missing():
    session = MagicMock()
    session.get.return_value = None
    with pytest.raises(NotFoundError, match="Source not found"):
        patch_source(session, 99, {"name": "X"})


def test_patch_source_empty_fields():
    session = MagicMock()
    session.get.return_value = _source()
    with pytest.raises(ConfigError, match="At least one field"):
        patch_source(session, 3, {})
    session.commit.assert_not_called()


def test_patch_source_partial_update():
    session = MagicMock()
    source = _source()
    session.get.return_value = source

    row = patch_source(
        session,
        3,
        {"name": " Data Biz ", "priority": "high", "enabled": False},
    )

    assert source.name == "Data Biz"
    assert source.priority == SourcePriority.high
    assert source.enabled is False
    assert source.updated_at is not None
    assert row["name"] == "Data Biz"
    assert row["priority"] == "high"
    assert row["enabled"] is False
    session.commit.assert_called_once()
    session.refresh.assert_called_once_with(source)
