"""Persisted ingest errors stay generic; details stay in logs."""

from types import SimpleNamespace
from unittest.mock import MagicMock

import httpx

from app.ingest import refresh_source
from app.models import IngestStatus


def test_refresh_source_softens_fetch_error(monkeypatch):
    source = SimpleNamespace(
        id=1,
        name="X",
        feed_url="https://example.com/feed",
        priority="normal",
        enabled=True,
        ingest_status=IngestStatus.fetching,
        last_fetch_at=None,
        freshness_note=None,
    )
    session = MagicMock()
    session.get.return_value = source
    monkeypatch.setattr(
        "app.ingest.fetch_bytes",
        lambda _url: (_ for _ in ()).throw(httpx.ConnectError("secret internal detail")),
    )
    result = refresh_source(session, source)
    assert source.freshness_note == "Refresh failed."
    assert source.ingest_status == IngestStatus.failed
    assert result["error"] == "Refresh failed."
