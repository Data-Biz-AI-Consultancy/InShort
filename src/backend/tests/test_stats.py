"""vault_stats helper (no live Postgres)."""

from unittest.mock import MagicMock

from app.stats import vault_stats


def test_vault_stats_empty():
    session = MagicMock()
    session.scalar.side_effect = [0, 0, 0, 0]
    session.execute.return_value.all.return_value = []

    result = vault_stats(session)

    assert result == {
        "total_articles": 0,
        "useful_pct": 0.0,
        "not_useful_pct": 0.0,
        "gold_count": 0,
        "gold_pct": 0.0,
        "sources": [],
    }


def test_vault_stats_global_and_per_source():
    session = MagicMock()
    session.scalar.side_effect = [50, 40, 10, 5]
    session.execute.return_value.all.return_value = [
        (1, "Datapreneur", 50, 40, 10, 5, 50, 75, 1.5),
    ]

    result = vault_stats(session)

    assert result["total_articles"] == 50
    assert result["useful_pct"] == 80.0
    assert result["not_useful_pct"] == 20.0
    assert result["sources"] == [
        {
            "source_id": 1,
            "name": "Datapreneur",
            "total_articles": 50,
            "useful_count": 40,
            "not_useful_count": 10,
            "gold_count": 5,
            "signal_ratio": 1.5,
            "quality": 1.5,
        }
    ]


def test_vault_stats_includes_null_source():
    session = MagicMock()
    session.scalar.side_effect = [3, 1, 1, 0]
    session.execute.return_value.all.return_value = [
        (None, None, 3, 1, 1, 0, 2, 2, 1.0),
    ]

    result = vault_stats(session)

    assert result["useful_pct"] == round((1 / 3) * 100, 2)
    assert result["sources"][0]["source_id"] is None
    assert result["sources"][0]["name"] is None
    assert result["sources"][0]["signal_ratio"] == 1.0
    assert result["sources"][0]["quality"] == 1.0
    assert result["sources"][0]["gold_count"] == 0
