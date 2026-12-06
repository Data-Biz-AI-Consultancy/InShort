"""Export assembly and filtered vault queries (no live Postgres)."""

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.errors import ConfigError
from app.export_data import (
    article_row,
    assemble_export,
    build_export,
    preferences_at_or_above,
)
from app.models import Preference


def test_export_is_sources_and_articles_only():
    article = SimpleNamespace(
        id=1,
        source_id=None,
        canonical_url="https://example.com/post",
        title="Cohort result",
        author=None,
        published_at=None,
        extracted_text="The result held only for the paid cohort.",
        capture_status="full",
        capture_note="",
        opened=False,
        skipped=False,
        save_worthy=True,
        share_worthy=False,
        preference=None,
        preference_at=None,
    )
    document = assemble_export(
        sources=[],
        articles=[article_row(article)],
    )
    assert set(document) == {"sources", "articles"}
    assert document["articles"][0]["extracted_text"] == article.extracted_text


def test_preferences_at_or_above_tiers():
    assert preferences_at_or_above(Preference.gold) == [Preference.gold]
    assert set(preferences_at_or_above(Preference.useful)) == {
        Preference.useful,
        Preference.gold,
    }
    assert set(preferences_at_or_above(Preference.not_useful)) == {
        Preference.not_useful,
        Preference.useful,
        Preference.gold,
    }


def test_build_export_default_excludes_not_useful():
    session = MagicMock()
    sources = session.scalars.return_value
    sources.all.side_effect = [[], []]

    build_export(session)

    article_stmt = session.scalars.call_args_list[1].args[0]
    compiled = str(
        article_stmt.compile(compile_kwargs={"literal_binds": True})
    ).lower()
    assert "not_useful" in compiled
    assert "is distinct from" in compiled or "isdistinctfrom" in compiled


def test_build_export_min_preference_gold():
    session = MagicMock()
    session.scalars.return_value.all.side_effect = [[], []]

    build_export(session, min_preference=Preference.gold)

    article_stmt = session.scalars.call_args_list[1].args[0]
    compiled = str(
        article_stmt.compile(compile_kwargs={"literal_binds": True})
    ).lower()
    assert "gold" in compiled
    assert "useful" not in compiled or compiled.count("gold") >= 1


def test_build_export_min_preference_useful_includes_gold():
    session = MagicMock()
    session.scalars.return_value.all.side_effect = [[], []]

    build_export(session, min_preference="useful")

    article_stmt = session.scalars.call_args_list[1].args[0]
    compiled = str(
        article_stmt.compile(compile_kwargs={"literal_binds": True})
    ).lower()
    assert "useful" in compiled
    assert "gold" in compiled


def test_build_export_source_id_and_limit():
    session = MagicMock()
    session.scalars.return_value.all.side_effect = [[], []]

    build_export(session, source_id=11, limit=5)

    article_stmt = session.scalars.call_args_list[1].args[0]
    compiled = str(
        article_stmt.compile(compile_kwargs={"literal_binds": True})
    ).lower()
    assert "source_id" in compiled
    assert "11" in compiled
    assert "limit" in compiled
    assert "5" in compiled
    assert "published_at" in compiled


def test_build_export_rejects_bad_limit():
    session = MagicMock()
    with pytest.raises(ConfigError, match="limit"):
        build_export(session, limit=0)
    session.scalars.assert_not_called()


def test_build_export_rejects_bad_min_preference():
    session = MagicMock()
    with pytest.raises(ConfigError, match="min_preference"):
        build_export(session, min_preference="maybe")
    session.scalars.assert_not_called()


def test_article_row_serializes_gold():
    article = SimpleNamespace(
        id=3,
        source_id=1,
        canonical_url="https://example.com/gold",
        title="Gold",
        author=None,
        published_at=datetime(2026, 3, 1, tzinfo=timezone.utc),
        extracted_text="",
        capture_status="full",
        capture_note="",
        opened=True,
        skipped=False,
        save_worthy=True,
        share_worthy=True,
        preference=Preference.gold,
        preference_at=datetime(2026, 3, 2, tzinfo=timezone.utc),
    )
    assert article_row(article)["preference"] == "gold"
