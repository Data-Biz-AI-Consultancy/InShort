"""bulk_set_preference helper (no live Postgres)."""

from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest

from app.errors import ConfigError
from app.models import Preference
from app.reading import bulk_set_preference


def test_bulk_set_preference_empty_ids():
    session = MagicMock()
    with pytest.raises(ConfigError, match="empty"):
        bulk_set_preference(session, [], Preference.useful)
    session.execute.assert_not_called()


def test_bulk_set_preference_updates_and_returns_rowcount(monkeypatch):
    fixed = datetime(2026, 3, 6, 12, 0, tzinfo=timezone.utc)

    class _FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return fixed

    monkeypatch.setattr("app.reading.datetime", _FixedDateTime)

    session = MagicMock()
    result = MagicMock()
    result.rowcount = 2
    session.execute.return_value = result

    updated = bulk_set_preference(session, [1, 2, 99], Preference.useful)

    assert updated == 2
    session.execute.assert_called_once()
    session.commit.assert_called_once()
    stmt = session.execute.call_args.args[0]
    compiled = str(stmt.compile(compile_kwargs={"literal_binds": True}))
    assert "preference" in compiled.lower()
    assert "2026-03-06" in compiled


def test_bulk_set_preference_rejects_over_cap():
    session = MagicMock()
    with pytest.raises(ConfigError, match="500"):
        bulk_set_preference(session, list(range(501)), Preference.not_useful)
