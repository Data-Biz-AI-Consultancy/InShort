"""mark_source_fetching helper (no live Postgres)."""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.errors import ConfigError, NotFoundError
from app.ingest import mark_source_fetching
from app.models import IngestStatus


def test_mark_source_fetching_missing():
    session = MagicMock()
    session.get.return_value = None
    with pytest.raises(NotFoundError, match="Source not found"):
        mark_source_fetching(session, 99)


def test_mark_source_fetching_disabled():
    session = MagicMock()
    session.get.return_value = SimpleNamespace(id=3, enabled=False)
    with pytest.raises(ConfigError, match="disabled"):
        mark_source_fetching(session, 3)
    session.commit.assert_not_called()


def test_mark_source_fetching_ok():
    session = MagicMock()
    source = SimpleNamespace(id=3, enabled=True, ingest_status=IngestStatus.pending)
    session.get.return_value = source
    assert mark_source_fetching(session, 3) == 3
    assert source.ingest_status == IngestStatus.fetching
    session.commit.assert_called_once()
