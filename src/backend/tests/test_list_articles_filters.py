"""list_articles filter helpers (no live Postgres)."""

from unittest.mock import MagicMock

import pytest

from app.errors import ConfigError
from app.reading import list_articles


def test_list_articles_rejects_bad_preference():
    session = MagicMock()
    with pytest.raises(ConfigError, match="preference"):
        list_articles(session, preference="maybe")
    session.execute.assert_not_called()


def test_list_articles_source_id_and_q_and_preference():
    session = MagicMock()
    session.execute.return_value.all.return_value = []

    rows = list_articles(
        session,
        preference="useful",
        source_id=7,
        q="doc%_x",
    )

    assert rows == []
    session.execute.assert_called_once()
    stmt = session.execute.call_args.args[0]
    compiled = str(stmt.compile(compile_kwargs={"literal_binds": True})).lower()
    assert "source_id" in compiled
    assert "like" in compiled
    assert "escape" in compiled
    assert r"doc\%\_x" in compiled or "doc\\%\\_x" in compiled
    assert "useful" in compiled


def test_list_articles_preference_none():
    session = MagicMock()
    session.execute.return_value.all.return_value = []
    list_articles(session, preference="none")
    stmt = session.execute.call_args.args[0]
    compiled = str(stmt.compile(compile_kwargs={"literal_binds": True})).lower()
    assert "preference" in compiled
    assert "is null" in compiled or "isnull" in compiled
