"""Reject unsafe outbound fetch targets (SSRF)."""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlsplit

MAX_REDIRECTS = 5
MAX_BODY_BYTES = 5 * 1024 * 1024

_BLOCKED_NETWORKS = (
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("100.64.0.0/10"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
)


class UnsafeURLError(ValueError):
    """URL is not allowed for outbound fetch."""


def assert_public_http_url(url: str) -> str:
    """Validate that ``url`` is an http(s) target that resolves to a public IP.

    Returns the stripped URL unchanged when safe. Raises ``UnsafeURLError`` otherwise.
    """
    cleaned = (url or "").strip()
    if not cleaned:
        raise UnsafeURLError("URL must be an http or https address.")
    parts = urlsplit(cleaned)
    if parts.scheme not in {"http", "https"}:
        raise UnsafeURLError("URL must be an http or https address.")
    host = parts.hostname
    if not host:
        raise UnsafeURLError("URL host is required.")
    _assert_hostname_shape(host)
    for address in _resolve_addresses(host):
        _assert_public_ip(address)
    return cleaned


def _assert_hostname_shape(host: str) -> None:
    try:
        ipaddress.ip_address(host)
        return
    except ValueError:
        pass
    # Single-label names (postgres, api, localhost) resolve inside Docker only.
    if "." not in host.rstrip("."):
        raise UnsafeURLError("URL host must be a public DNS name.")


def _resolve_addresses(host: str) -> list[ipaddress.IPv4Address | ipaddress.IPv6Address]:
    try:
        literal = ipaddress.ip_address(host)
    except ValueError:
        literal = None
    if literal is not None:
        return [literal]
    try:
        infos = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise UnsafeURLError("URL host could not be resolved.") from exc
    addresses: list[ipaddress.IPv4Address | ipaddress.IPv6Address] = []
    seen: set[str] = set()
    for info in infos:
        sockaddr = info[4]
        if not sockaddr:
            continue
        raw = sockaddr[0]
        if raw in seen:
            continue
        seen.add(raw)
        try:
            addresses.append(ipaddress.ip_address(raw))
        except ValueError:
            continue
    if not addresses:
        raise UnsafeURLError("URL host could not be resolved.")
    return addresses


def _assert_public_ip(address: ipaddress.IPv4Address | ipaddress.IPv6Address) -> None:
    if address.is_unspecified or address.is_loopback or address.is_link_local:
        raise UnsafeURLError("URL must not target a private or local address.")
    if address.is_private or address.is_reserved or address.is_multicast:
        raise UnsafeURLError("URL must not target a private or local address.")
    for network in _BLOCKED_NETWORKS:
        if address in network:
            raise UnsafeURLError("URL must not target a private or local address.")
