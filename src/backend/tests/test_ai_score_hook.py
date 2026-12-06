"""Dormant score_article hook."""

from unittest.mock import patch

from app.ai_score import score_article
from app.config import AppConfig


def test_score_article_disabled_without_key():
    cfg = AppConfig(database_url="postgresql+psycopg://x", ollama_api_key=None)
    with patch("app.ai_score.get_config", return_value=cfg):
        assert score_article(title="t", extracted_text="body", source_name="s") is None