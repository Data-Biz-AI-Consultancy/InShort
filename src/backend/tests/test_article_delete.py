"""Article delete helper (no live Postgres)."""

from unittest.mock import MagicMock

import pytest

from app.errors import NotFoundError
from app.reading import delete_article


def test_delete_article_missing():
    session = MagicMock()
    session.get.return_value = None
    with pytest.raises(NotFoundError, match="Article not found"):
        delete_article(session, 99)


def test_delete_article_ok():
    session = MagicMock()
    article = MagicMock()
    session.get.return_value = article
    delete_article(session, 3)
    session.delete.assert_called_once_with(article)
    session.commit.assert_called_once()
