"""Preference and ingest status serialization helpers."""

from datetime import datetime, timezone
from types import SimpleNamespace

from app.export_data import article_row, source_row
from app.models import IngestStatus, Preference
from app.serialize import article_list_item


def test_article_list_item_includes_preference_fields():
    article = SimpleNamespace(
        id=1,
        title="Example",
        published_at=None,
        capture_status="full",
        capture_note="",
        opened=False,
        skipped=False,
        save_worthy=False,
        share_worthy=False,
        preference=Preference.useful,
        preference_at=datetime(2026, 12, 6, tzinfo=timezone.utc),
    )
    source = SimpleNamespace(name="Datapreneur", priority="high")
    row = article_list_item(article, source)
    assert row["preference"] == "useful"
    assert row["preference_at"] == "2026-12-06T00:00:00+00:00"
    assert "summary" not in row


def test_export_rows_include_ingest_and_preference():
    source = SimpleNamespace(
        id=1,
        name="Datapreneur",
        feed_url="https://example.com/feed",
        priority="high",
        enabled=True,
        ingest_status=IngestStatus.ready,
        last_fetch_at=None,
        freshness_note=None,
    )
    article = SimpleNamespace(
        id=2,
        source_id=1,
        canonical_url="https://example.com/a",
        title="A",
        author=None,
        published_at=None,
        extracted_text="",
        capture_status="full",
        capture_note="",
        opened=False,
        skipped=False,
        save_worthy=False,
        share_worthy=False,
        preference=Preference.not_useful,
        preference_at=None,
    )
    assert source_row(source)["ingest_status"] == "ready"
    assert article_row(article)["preference"] == "not_useful"


def test_article_list_item_serializes_gold():
    article = SimpleNamespace(
        id=3,
        title="Gold piece",
        published_at=None,
        capture_status="full",
        capture_note="",
        opened=True,
        skipped=False,
        save_worthy=True,
        share_worthy=True,
        preference=Preference.gold,
        preference_at=datetime(2026, 12, 6, tzinfo=timezone.utc),
    )
    source = SimpleNamespace(name="Datapreneur", priority="high")
    row = article_list_item(article, source)
    assert row["preference"] == "gold"
