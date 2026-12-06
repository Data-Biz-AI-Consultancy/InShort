"""vault_overview helper (no live Postgres)."""

from datetime import datetime, timezone
from unittest.mock import MagicMock

from app.overview import STALE_AFTER_DAYS, stale_cutoff, vault_overview
from app.source_kind import KNOWN_SOURCE_KINDS


def test_stale_cutoff_is_14_days():
    now = datetime(2026, 3, 20, tzinfo=timezone.utc)
    assert stale_cutoff(now).isoformat() == "2026-03-06T00:00:00+00:00"
    assert STALE_AFTER_DAYS == 14


def test_vault_overview_empty():
    session = MagicMock()
    # sources_total, sources_enabled, total, to_review, stale, processed, read,
    # signal, noise, gold
    session.scalar.side_effect = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    session.scalars.return_value.all.return_value = []

    result = vault_overview(session)

    assert result["sources_total"] == 0
    assert result["sources_enabled"] == 0
    assert result["to_review"] == 0
    assert result["stale_count"] == 0
    assert result["processed_count"] == 0
    assert result["read_count"] == 0
    assert result["stale_pct"] == 0.0
    assert result["stale_after_days"] == 14
    assert result["total_articles"] == 0
    assert result["signal_pct"] == 0.0
    assert [row["id"] for row in result["source_kinds"]] == [
        kind.id for kind in KNOWN_SOURCE_KINDS
    ]
    assert all(row["source_count"] == 0 for row in result["source_kinds"])


def test_vault_overview_counts_and_kinds():
    session = MagicMock()
    # sources_total, sources_enabled, total, to_review, stale, processed, read,
    # signal, noise, gold
    session.scalar.side_effect = [8, 7, 50, 9, 3, 38, 22, 20, 10, 8]
    session.scalars.return_value.all.return_value = [
        "https://a.substack.com/feed",
        "https://www.youtube.com/feeds/videos.xml?channel_id=1",
        "https://odd.example.com/atom.xml",
    ]

    result = vault_overview(session)

    assert result["sources_total"] == 8
    assert result["sources_enabled"] == 7
    assert result["to_review"] == 9
    assert result["stale_count"] == 3
    assert result["stale_pct"] == 6.0
    assert result["processed_count"] == 38
    assert result["processed_pct"] == 76.0
    assert result["read_count"] == 22
    assert result["read_pct"] == 44.0
    assert result["total_articles"] == 50
    assert result["signal_count"] == 20
    assert result["noise_count"] == 10
    assert result["gold_count"] == 8
    assert result["signal_pct"] == 40.0
    assert result["noise_pct"] == 20.0
    assert result["gold_pct"] == 16.0
    by_id = {row["id"]: row["source_count"] for row in result["source_kinds"]}
    assert by_id["substack"] == 1
    assert by_id["youtube"] == 1
    assert by_id["other"] == 1
