"""Source add/delete helpers (no live Postgres)."""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.errors import ConflictError, ConfigError, NotFoundError
from app.ingest import add_source, delete_source
from app.models import IngestStatus, SourcePriority


@pytest.fixture(autouse=True)
def _allow_public_feed_urls(monkeypatch):
    monkeypatch.setattr(
        "app.ingest.assert_public_http_url",
        lambda url: (url or "").strip(),
    )


def test_add_source_requires_name_and_url():
    session = MagicMock()
    with pytest.raises(ConfigError, match="name"):
        add_source(session, name="  ", feed_url="https://example.com/feed")
    with pytest.raises(ConfigError, match="feed_url"):
        add_source(session, name="X", feed_url="")


def test_add_source_rejects_unsafe_url(monkeypatch):
    from app.url_safety import UnsafeURLError

    monkeypatch.setattr(
        "app.ingest.assert_public_http_url",
        lambda _url: (_ for _ in ()).throw(UnsafeURLError("URL must not target a private or local address.")),
    )
    session = MagicMock()
    with pytest.raises(ConfigError, match="private or local"):
        add_source(session, name="X", feed_url="http://127.0.0.1/feed")


def test_add_source_conflict():
    session = MagicMock()
    session.scalar.return_value = 1
    with pytest.raises(ConflictError, match="already exists"):
        add_source(session, name="X", feed_url="https://example.com/feed")


def test_add_source_persists_pending():
    session = MagicMock()
    session.scalar.return_value = None

    def refresh(obj):
        obj.id = 9
        obj.priority = SourcePriority.high
        obj.enabled = True
        obj.ingest_status = IngestStatus.pending
        obj.last_fetch_at = None
        obj.freshness_note = None

    session.refresh.side_effect = refresh
    row = add_source(
        session,
        name=" Data Biz ",
        feed_url=" https://jimmypang.substack.com/feed ",
        priority="high",
    )
    assert row["id"] == 9
    assert row["name"] == "Data Biz"
    assert row["feed_url"] == "https://jimmypang.substack.com/feed"
    assert row["priority"] == "high"
    assert row["ingest_status"] == "pending"
    session.add.assert_called_once()
    session.commit.assert_called_once()


def test_delete_source_missing():
    session = MagicMock()
    session.get.return_value = None
    with pytest.raises(NotFoundError):
        delete_source(session, 99)


def test_delete_source_ok():
    session = MagicMock()
    source = SimpleNamespace(id=3)
    session.get.return_value = source
    delete_source(session, 3)
    session.delete.assert_called_once_with(source)
    session.commit.assert_called_once()
