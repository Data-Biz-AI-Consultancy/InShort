"""Queue ranking helpers (no live Postgres)."""

from app.models import Preference
from app.rank import (
    DEFAULT_SOURCE_QUALITY,
    compute_source_quality,
    preference_weight_value,
)


def test_preference_weights():
    assert preference_weight_value(Preference.gold) == 2
    assert preference_weight_value(Preference.useful) == 1
    assert preference_weight_value(Preference.not_useful) == 0
    assert preference_weight_value(None) is None


def test_compute_source_quality_weighted_mean():
    assert compute_source_quality([2, 2]) == 2.0
    assert compute_source_quality([2, 1, 0]) == 1.0
    assert compute_source_quality([]) == DEFAULT_SOURCE_QUALITY


def test_articles_query_order_includes_rank_score():
    from app.reading import _articles_query

    stmt = _articles_query()
    compiled = str(stmt.compile(compile_kwargs={"literal_binds": True})).lower()
    assert "ai_score" in compiled
    assert "source_quality" in compiled or "coalesce" in compiled
    assert "desc" in compiled