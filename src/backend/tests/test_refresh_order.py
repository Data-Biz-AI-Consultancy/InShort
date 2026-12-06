"""Full refresh source ordering (no live Postgres)."""

from unittest.mock import MagicMock

from app.ingest import mark_sources_fetching


def test_mark_sources_fetching_orders_by_priority_quality_staleness():
    session = MagicMock()
    session.scalars.return_value.all.return_value = []
    mark_sources_fetching(session)
    stmt = session.scalars.call_args.args[0]
    compiled = str(stmt.compile(compile_kwargs={"literal_binds": True})).lower()
    assert "priority" in compiled or "high" in compiled
    assert "source_quality" in compiled or "coalesce" in compiled
    assert "last_fetch_at" in compiled
    assert "nullsfirst" in compiled.replace(" ", "") or "nulls_first" in compiled
    session.commit.assert_called_once()