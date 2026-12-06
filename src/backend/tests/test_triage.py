"""list_triage_articles helper (no live Postgres)."""

from unittest.mock import MagicMock

import pytest

from app.errors import ConfigError
from app.reading import list_triage_articles


def test_list_triage_rejects_bad_limit():
    session = MagicMock()
    with pytest.raises(ConfigError, match="limit"):
        list_triage_articles(session, limit=0)
    with pytest.raises(ConfigError, match="limit"):
        list_triage_articles(session, limit=101)
    session.execute.assert_not_called()


def test_list_triage_rejects_negative_offset():
    session = MagicMock()
    with pytest.raises(ConfigError, match="offset"):
        list_triage_articles(session, offset=-1)
    session.execute.assert_not_called()


def test_list_triage_filters_unrated_and_paginates():
    session = MagicMock()
    session.execute.return_value.all.return_value = []

    rows = list_triage_articles(
        session,
        source_id=3,
        q="docs",
        limit=10,
        offset=5,
    )

    assert rows == []
    session.execute.assert_called_once()
    stmt = session.execute.call_args.args[0]
    compiled = str(stmt.compile(compile_kwargs={"literal_binds": True})).lower()
    assert "preference" in compiled
    assert "is null" in compiled or "isnull" in compiled
    assert "source_id" in compiled
    assert "like" in compiled
    assert "limit" in compiled
    assert "offset" in compiled


def test_list_triage_returns_full_detail_fields():
    article = MagicMock()
    article.id = 9
    article.title = "Hello"
    article.published_at = None
    article.capture_status = MagicMock(value="full")
    article.capture_note = ""
    article.opened = False
    article.skipped = False
    article.save_worthy = False
    article.share_worthy = False
    article.preference = None
    article.preference_at = None
    article.ai_score = None
    article.ai_scored_at = None
    article.canonical_url = "https://example.com/a"
    article.author = "Ada"
    article.extracted_text = "full body text"

    source = MagicMock()
    source.name = "Datapreneur"
    source.priority = MagicMock(value="high")

    session = MagicMock()
    session.execute.return_value.all.return_value = [(article, source, 0.5, None)]

    rows = list_triage_articles(session)
    assert len(rows) == 1
    item = rows[0]
    assert item["id"] == 9
    assert item["extracted_text"] == "full body text"
    assert item["canonical_url"] == "https://example.com/a"
    assert item["author"] == "Ada"
    assert item["preference"] is None
    assert item["source_name"] == "Datapreneur"
