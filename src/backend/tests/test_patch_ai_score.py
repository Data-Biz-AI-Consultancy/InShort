"""patch_article ai_score validation (no live Postgres)."""

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from app.errors import ConfigError
from app.models import Preference
from app.reading import patch_article


def _article(**kwargs):
    defaults = dict(
        id=1,
        source_id=2,
        preference=None,
        preference_at=None,
        ai_score=None,
        ai_scored_at=None,
        opened=False,
        skipped=False,
        save_worthy=False,
        share_worthy=False,
        title="t",
        canonical_url="https://example.com/a",
        author=None,
        published_at=None,
        extracted_text="",
        capture_status=SimpleNamespace(value="full"),
        capture_note="",
    )
    defaults.update(kwargs)
    return SimpleNamespace(**defaults)


@patch("app.reading.article_detail")
def test_patch_ai_score_sets_timestamp(mock_detail):
    session = MagicMock()
    article = _article()
    session.get.return_value = article
    mock_detail.return_value = {"id": 1, "ai_score": 0.9}

    patch_article(session, 1, {"ai_score": 0.9})

    assert article.ai_score == 0.9
    assert article.ai_scored_at is not None
    session.commit.assert_called_once()


@patch("app.reading.article_detail")
def test_patch_ai_score_clear(mock_detail):
    session = MagicMock()
    article = _article(ai_score=0.5, ai_scored_at=datetime.now(timezone.utc))
    session.get.return_value = article
    mock_detail.return_value = {"id": 1}

    patch_article(session, 1, {"ai_score": None})

    assert article.ai_score is None
    assert article.ai_scored_at is None


def test_patch_ai_score_rejects_out_of_range():
    session = MagicMock()
    session.get.return_value = _article()
    with pytest.raises(ConfigError, match="between 0 and 1"):
        patch_article(session, 1, {"ai_score": 1.5})
    session.commit.assert_not_called()


@patch("app.reading.article_detail")
def test_patch_preference_still_works(mock_detail):
    session = MagicMock()
    article = _article()
    session.get.return_value = article
    mock_detail.return_value = {"id": 1}

    patch_article(session, 1, {"preference": Preference.gold.value})

    assert article.preference == Preference.gold
    assert article.preference_at is not None