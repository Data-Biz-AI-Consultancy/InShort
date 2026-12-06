"""vault_overview helper (no live Postgres)."""

from unittest.mock import MagicMock

from app.overview import vault_overview
from app.source_kind import KNOWN_SOURCE_KINDS


def test_vault_overview_empty():
    session = MagicMock()
    session.scalar.side_effect = [0, 0, 0, 0, 0, 0, 0]
    session.scalars.return_value.all.return_value = []

    result = vault_overview(session)

    assert result["sources_total"] == 0
    assert result["sources_enabled"] == 0
    assert result["to_review"] == 0
    assert result["total_articles"] == 0
    assert result["signal_pct"] == 0.0
    assert [row["id"] for row in result["source_kinds"]] == [
        kind.id for kind in KNOWN_SOURCE_KINDS
    ]
    assert all(row["source_count"] == 0 for row in result["source_kinds"])


def test_vault_overview_counts_and_kinds():
    session = MagicMock()
    # sources_total, sources_enabled, total, to_review, signal, noise, gold
    session.scalar.side_effect = [8, 7, 50, 12, 20, 10, 8]
    session.scalars.return_value.all.return_value = [
        "https://a.substack.com/feed",
        "https://www.youtube.com/feeds/videos.xml?channel_id=1",
        "https://odd.example.com/atom.xml",
    ]

    result = vault_overview(session)

    assert result["sources_total"] == 8
    assert result["sources_enabled"] == 7
    assert result["to_review"] == 12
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
