"""vault_overview helper (no live Postgres)."""

from unittest.mock import MagicMock

from app.overview import INGEST_CHANNELS, vault_overview


def test_ingest_channels_rss_active():
    assert any(
        channel["id"] == "rss" and channel["status"] == "active"
        for channel in INGEST_CHANNELS
    )
    assert any(channel["status"] == "planned" for channel in INGEST_CHANNELS)


def test_vault_overview_empty():
    session = MagicMock()
    session.scalar.side_effect = [0, 0, 0, 0, 0, 0, 0]

    result = vault_overview(session)

    assert result["sources_total"] == 0
    assert result["sources_enabled"] == 0
    assert result["to_review"] == 0
    assert result["total_articles"] == 0
    assert result["signal_pct"] == 0.0
    assert result["noise_pct"] == 0.0
    assert result["gold_pct"] == 0.0
    assert result["channels"] == [dict(c) for c in INGEST_CHANNELS]


def test_vault_overview_counts():
    session = MagicMock()
    # sources_total, sources_enabled, total, to_review, signal, noise, gold
    session.scalar.side_effect = [8, 7, 50, 12, 20, 10, 8]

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
