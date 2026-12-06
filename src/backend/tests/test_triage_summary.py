"""On-demand triage executive summary (no live Postgres or Ollama)."""

from unittest.mock import MagicMock, patch

import httpx
import pytest

from app.config import AppConfig
from app.errors import ConfigError, ServiceUnavailableError
from app.ollama_client import chat_completions
from app.triage_summary import (
    TRIAGE_SUMMARY_LIMIT_MAX,
    build_summary_messages,
    excerpt_text,
    generate_triage_summary,
    resolve_ollama_api_key,
)


def test_excerpt_text_truncates():
    long = "a" * 100
    assert len(excerpt_text(long, max_chars=20)) == 20
    assert excerpt_text(long, max_chars=20).endswith("…")


def test_build_summary_messages_grounded_in_articles():
    messages = build_summary_messages(
        [
            {
                "id": 7,
                "source_name": "Feed",
                "title": "Hello world",
                "extracted_text": "Body text here.",
            }
        ]
    )
    assert messages[0]["role"] == "system"
    user = messages[1]["content"]
    assert "id=7" in user
    assert "Hello world" in user
    assert "Body text here." in user
    assert "do not invent" in messages[0]["content"].lower()


def test_generate_summary_requires_key_when_queue_non_empty():
    session = MagicMock()
    cfg = AppConfig(database_url="postgresql+psycopg://x", ollama_api_key=None)
    article_row = {
        "id": 1,
        "title": "T",
        "source_name": "S",
        "extracted_text": "x",
        "capture_note": "",
    }
    with patch("app.triage_summary.get_config", return_value=cfg):
        with patch(
            "app.triage_summary.list_triage_articles",
            return_value=[article_row],
        ):
            with pytest.raises(ServiceUnavailableError, match="OLLAMA_API_KEY"):
                generate_triage_summary(session)


def test_generate_summary_empty_queue_without_key():
    session = MagicMock()
    cfg = AppConfig(database_url="postgresql+psycopg://x", ollama_api_key=None)
    with patch("app.triage_summary.get_config", return_value=cfg):
        with patch("app.triage_summary.list_triage_articles", return_value=[]):
            result = generate_triage_summary(session)
    assert result["article_count"] == 0
    assert result["article_ids"] == []
    assert "No unrated articles" in result["summary"]


def test_generate_summary_rejects_bad_limit():
    session = MagicMock()
    with pytest.raises(ConfigError, match="limit"):
        generate_triage_summary(session, limit=0)
    with pytest.raises(ConfigError, match="limit"):
        generate_triage_summary(session, limit=TRIAGE_SUMMARY_LIMIT_MAX + 1)


def test_chat_completions_missing_key():
    cfg = AppConfig(database_url="postgresql+psycopg://x", ollama_api_key=None)
    with patch("app.ollama_client.get_config", return_value=cfg):
        with pytest.raises(ServiceUnavailableError, match="OLLAMA_API_KEY"):
            chat_completions([{"role": "user", "content": "hi"}])


def test_resolve_ollama_api_key_prefers_request():
    assert resolve_ollama_api_key(" from-ui ", env_key="env-key") == "from-ui"
    assert resolve_ollama_api_key("", env_key="env-key") == "env-key"
    assert resolve_ollama_api_key(None, env_key="env-key") == "env-key"
    assert resolve_ollama_api_key("  ", env_key=None) is None


def test_generate_summary_uses_request_key_when_env_missing():
    session = MagicMock()
    cfg = AppConfig(database_url="postgresql+psycopg://x", ollama_api_key=None)
    rows = [
        {
            "id": 3,
            "title": "A",
            "source_name": "S",
            "extracted_text": "body",
            "capture_note": "",
        }
    ]
    seen: dict[str, str | None] = {}

    def fake_chat(_messages, *, api_key=None):
        seen["api_key"] = api_key
        return "Brief."

    with patch("app.triage_summary.get_config", return_value=cfg):
        with patch("app.triage_summary.list_triage_articles", return_value=rows):
            with patch("app.triage_summary.chat_completions", side_effect=fake_chat):
                result = generate_triage_summary(session, ollama_api_key="user-supplied")
    assert seen["api_key"] == "user-supplied"
    assert result["summary"] == "Brief."
    assert "user-supplied" not in str(result)


def test_generate_summary_env_fallback_when_request_empty():
    session = MagicMock()
    cfg = AppConfig(database_url="postgresql+psycopg://x", ollama_api_key="env-key")
    rows = [
        {
            "id": 4,
            "title": "A",
            "source_name": "S",
            "extracted_text": "body",
            "capture_note": "",
        }
    ]
    seen: dict[str, str | None] = {}

    def fake_chat(_messages, *, api_key=None):
        seen["api_key"] = api_key
        return "Env brief."

    with patch("app.triage_summary.get_config", return_value=cfg):
        with patch("app.triage_summary.list_triage_articles", return_value=rows):
            with patch("app.triage_summary.chat_completions", side_effect=fake_chat):
                result = generate_triage_summary(session, ollama_api_key=None)
    assert seen["api_key"] == "env-key"
    assert result["summary"] == "Env brief."
    assert "env-key" not in str(result)


def test_chat_completions_request_key_without_env():
    cfg = AppConfig(database_url="postgresql+psycopg://x", ollama_api_key=None)

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["authorization"] == "Bearer override-key"
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "ok"}}]},
        )

    transport = httpx.MockTransport(handler)
    real_client = httpx.Client

    def client_factory(**kwargs):
        kwargs["transport"] = transport
        return real_client(**kwargs)

    with patch("app.ollama_client.get_config", return_value=cfg):
        with patch("app.ollama_client.httpx.Client", client_factory):
            text = chat_completions(
                [{"role": "user", "content": "hi"}],
                api_key="override-key",
            )
    assert text == "ok"


def test_chat_completions_success():
    cfg = AppConfig(
        database_url="postgresql+psycopg://x",
        ollama_api_key="test-key",
        ollama_base_url="https://ollama.com/v1",
        ollama_model="gemma4:31b",
    )

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == httpx.URL("https://ollama.com/v1/chat/completions")
        assert request.headers["authorization"] == "Bearer test-key"
        body = request.read().decode()
        assert "gemma4:31b" in body
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": "Themes: testing."}}],
            },
        )

    transport = httpx.MockTransport(handler)
    real_client = httpx.Client

    def client_factory(**kwargs):
        kwargs["transport"] = transport
        return real_client(**kwargs)

    with patch("app.ollama_client.get_config", return_value=cfg):
        with patch("app.ollama_client.httpx.Client", client_factory):
            text = chat_completions(
                [{"role": "user", "content": "summarize"}],
            )
    assert text == "Themes: testing."


def test_generate_summary_calls_model(monkeypatch):
    session = MagicMock()
    cfg = AppConfig(
        database_url="postgresql+psycopg://x",
        ollama_api_key="k",
        ollama_model="gemma4:31b",
    )
    rows = [
        {
            "id": 2,
            "title": "A",
            "source_name": "S",
            "extracted_text": "body",
            "capture_note": "",
        }
    ]
    monkeypatch.setattr("app.triage_summary.get_config", lambda: cfg)
    monkeypatch.setattr(
        "app.triage_summary.list_triage_articles",
        lambda *a, **k: rows,
    )
    monkeypatch.setattr(
        "app.triage_summary.chat_completions",
        lambda _messages, **_: "Standouts: article 2.",
    )
    result = generate_triage_summary(session, limit=5)
    assert result["summary"] == "Standouts: article 2."
    assert result["article_ids"] == [2]
    assert result["article_count"] == 1
    assert result["model"] == "gemma4:31b"