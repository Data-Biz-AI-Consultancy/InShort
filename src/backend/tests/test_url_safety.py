"""SSRF checks for outbound fetch targets."""

import ipaddress
from unittest.mock import patch

import httpx
import pytest

from app.extract import fetch_bytes, fetch_page
from app.url_safety import UnsafeURLError, assert_public_http_url


def test_rejects_non_http_schemes():
    with pytest.raises(UnsafeURLError, match="http or https"):
        assert_public_http_url("file:///etc/passwd")
    with pytest.raises(UnsafeURLError, match="http or https"):
        assert_public_http_url("ftp://example.com/feed")


def test_rejects_empty_and_missing_host():
    with pytest.raises(UnsafeURLError):
        assert_public_http_url("")
    with pytest.raises(UnsafeURLError, match="host"):
        assert_public_http_url("https:///path")


def test_rejects_single_label_host():
    with pytest.raises(UnsafeURLError, match="public DNS"):
        assert_public_http_url("http://postgres/feed")


def test_rejects_literal_private_and_metadata_ips():
    blocked = (
        "http://127.0.0.1/",
        "http://10.0.0.5/",
        "http://192.168.1.1/",
        "http://169.254.169.254/latest/meta-data/",
        "http://100.64.1.1/",
        "http://[::1]/",
    )
    for url in blocked:
        with pytest.raises(UnsafeURLError, match="private or local"):
            assert_public_http_url(url)


def test_rejects_hostname_resolving_to_private(monkeypatch):
    monkeypatch.setattr(
        "app.url_safety.socket.getaddrinfo",
        lambda *_args, **_kwargs: [
            (0, 0, 0, "", ("10.1.2.3", 0)),
        ],
    )
    with pytest.raises(UnsafeURLError, match="private or local"):
        assert_public_http_url("https://internal.example/feed")


def test_rejects_unresolved_host(monkeypatch):
    def boom(*_args, **_kwargs):
        raise __import__("socket").gaierror("name or service not known")

    monkeypatch.setattr("app.url_safety.socket.getaddrinfo", boom)
    with pytest.raises(UnsafeURLError, match="could not be resolved"):
        assert_public_http_url("https://no-such-host.invalid/feed")


def test_allows_public_resolved_host(monkeypatch):
    monkeypatch.setattr(
        "app.url_safety.socket.getaddrinfo",
        lambda *_args, **_kwargs: [
            (0, 0, 0, "", ("93.184.216.34", 0)),
        ],
    )
    assert assert_public_http_url("https://example.com/feed") == "https://example.com/feed"


def test_fetch_rejects_redirect_to_private(monkeypatch):
    def getaddrinfo(host, *_args, **_kwargs):
        if host == "public.example":
            return [(0, 0, 0, "", ("93.184.216.34", 0))]
        raise OSError("unexpected resolve")

    monkeypatch.setattr("app.url_safety.socket.getaddrinfo", getaddrinfo)

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/start":
            return httpx.Response(302, headers={"Location": "http://127.0.0.1/secret"})
        return httpx.Response(200, content=b"ok")

    transport = httpx.MockTransport(handler)
    real_client = httpx.Client

    def client_factory(**kwargs):
        kwargs["transport"] = transport
        return real_client(**kwargs)

    with patch("app.extract.httpx.Client", client_factory):
        with pytest.raises(UnsafeURLError, match="private or local"):
            fetch_bytes("https://public.example/start")


def test_fetch_rejects_oversize_body(monkeypatch):
    monkeypatch.setattr("app.extract.assert_public_http_url", lambda url: url)
    monkeypatch.setattr("app.extract.MAX_BODY_BYTES", 16)

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"x" * 64)

    transport = httpx.MockTransport(handler)
    real_client = httpx.Client

    def client_factory(**kwargs):
        kwargs["transport"] = transport
        return real_client(**kwargs)

    with patch("app.extract.httpx.Client", client_factory):
        with pytest.raises(UnsafeURLError, match="size limit"):
            fetch_bytes("https://public.example/big")


def test_fetch_page_softens_errors(monkeypatch):
    monkeypatch.setattr(
        "app.extract.assert_public_http_url",
        lambda _url: (_ for _ in ()).throw(UnsafeURLError("blocked")),
    )
    text, html, error = fetch_page("https://evil.example/")
    assert text == ""
    assert html == ""
    assert error == "Fetch failed."


def test_blocked_networks_cover_cgnat():
    address = ipaddress.ip_address("100.64.0.1")
    with pytest.raises(UnsafeURLError):
        assert_public_http_url(f"http://{address}/")
