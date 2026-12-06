"""Ollama Cloud API key probe (no live network)."""

from unittest.mock import patch

import httpx
import pytest
from fastapi import HTTPException

from app.config import AppConfig
from app.errors import ServiceUnavailableError, UpstreamError
from app.ollama_client import list_models
from app.ollama_probe import probe_ollama_api_key
from app.routes.ollama import OllamaKeyTestIn, post_ollama_test


def test_list_models_success():
    cfg = AppConfig(
        database_url="postgresql+psycopg://x",
        ollama_api_key="test-key",
        ollama_base_url="https://ollama.com/v1",
    )

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == httpx.URL("https://ollama.com/v1/models")
        assert request.headers["authorization"] == "Bearer test-key"
        return httpx.Response(
            200,
            json={"data": [{"id": "gemma4:31b"}, {"id": "llama3.2"}]},
        )

    transport = httpx.MockTransport(handler)
    real_client = httpx.Client

    def client_factory(**kwargs):
        kwargs["transport"] = transport
        return real_client(**kwargs)

    with patch("app.ollama_client.get_config", return_value=cfg):
        with patch("app.ollama_client.httpx.Client", client_factory):
            ids = list_models()
    assert ids == ["gemma4:31b", "llama3.2"]


def test_list_models_rejects_unauthorized():
    cfg = AppConfig(
        database_url="postgresql+psycopg://x",
        ollama_api_key=None,
    )

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "unauthorized"})

    transport = httpx.MockTransport(handler)
    real_client = httpx.Client

    def client_factory(**kwargs):
        kwargs["transport"] = transport
        return real_client(**kwargs)

    with patch("app.ollama_client.get_config", return_value=cfg):
        with patch("app.ollama_client.httpx.Client", client_factory):
            with pytest.raises(UpstreamError, match="rejected"):
                list_models(api_key="bad-key")


def test_list_models_missing_key():
    cfg = AppConfig(database_url="postgresql+psycopg://x", ollama_api_key=None)
    with patch("app.ollama_client.get_config", return_value=cfg):
        with pytest.raises(ServiceUnavailableError, match="OLLAMA_API_KEY"):
            list_models()


def test_probe_ollama_api_key_uses_request_key():
    cfg = AppConfig(database_url="postgresql+psycopg://x", ollama_api_key=None)
    with patch("app.ollama_probe.get_config", return_value=cfg):
        with patch("app.ollama_probe.list_models", return_value=["m1"]) as mock_list:
            result = probe_ollama_api_key(ollama_api_key="  ui-key  ")
    mock_list.assert_called_once_with(api_key="ui-key")
    assert result == {
        "ok": True,
        "message": "Ollama Cloud API key works (1 model visible).",
    }
    assert "ui-key" not in str(result)


def test_probe_ollama_api_key_falls_back_to_env():
    cfg = AppConfig(database_url="postgresql+psycopg://x", ollama_api_key="env-key")
    with patch("app.ollama_probe.get_config", return_value=cfg):
        with patch("app.ollama_probe.list_models", return_value=[]) as mock_list:
            result = probe_ollama_api_key(ollama_api_key=None)
    mock_list.assert_called_once_with(api_key="env-key")
    assert result["ok"] is True
    assert result["message"] == "Ollama Cloud API key works."
    assert "env-key" not in str(result)


def test_probe_ollama_api_key_requires_key():
    cfg = AppConfig(database_url="postgresql+psycopg://x", ollama_api_key=None)
    with patch("app.ollama_probe.get_config", return_value=cfg):
        with pytest.raises(ServiceUnavailableError, match="OLLAMA_API_KEY"):
            probe_ollama_api_key()


def test_post_ollama_test_route_success(monkeypatch):
    monkeypatch.setattr(
        "app.routes.ollama.probe_ollama_api_key",
        lambda *, ollama_api_key=None: {
            "ok": True,
            "message": "Ollama Cloud API key works (2 models visible).",
        },
    )
    body = post_ollama_test(OllamaKeyTestIn(ollama_api_key="sk-test"))
    assert body["ok"] is True
    assert "works" in body["message"]
    assert "sk-test" not in str(body)


def test_post_ollama_test_route_upstream(monkeypatch):
    def boom(*, ollama_api_key=None):
        raise UpstreamError("Ollama Cloud rejected the API key.")

    monkeypatch.setattr("app.routes.ollama.probe_ollama_api_key", boom)
    with pytest.raises(HTTPException) as exc_info:
        post_ollama_test(OllamaKeyTestIn(ollama_api_key="bad"))
    assert exc_info.value.status_code == 502
    assert exc_info.value.detail == "Ollama Cloud rejected the API key."


def test_post_ollama_test_route_missing_key(monkeypatch):
    def boom(*, ollama_api_key=None):
        raise ServiceUnavailableError("OLLAMA_API_KEY is not configured.")

    monkeypatch.setattr("app.routes.ollama.probe_ollama_api_key", boom)
    with pytest.raises(HTTPException) as exc_info:
        post_ollama_test(OllamaKeyTestIn())
    assert exc_info.value.status_code == 503
    assert "OLLAMA_API_KEY" in str(exc_info.value.detail)
