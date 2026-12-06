"""Fetch a page or feed and turn HTML into text. Does not follow extra links."""

from __future__ import annotations

import logging
import re
from html import unescape
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

import httpx
import trafilatura

from app.url_safety import MAX_BODY_BYTES, MAX_REDIRECTS, UnsafeURLError, assert_public_http_url

USER_AGENT = "InShortPilot/0.1"
FETCH_TIMEOUT = 20.0
_GENERIC_FETCH_ERROR = "Fetch failed."
_DROP_QUERY = {"fbclid", "gclid", "mc_cid", "mc_eid"}
_TAG = re.compile(r"<[^>]+>")
_SPACE = re.compile(r"\s+")
logger = logging.getLogger(__name__)


def canonical_url(url: str) -> str:
    parts = urlsplit(url.strip())
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        raise ValueError("URL must be an http or https address.")
    query = [
        (key, value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if not key.lower().startswith("utm_") and key.lower() not in _DROP_QUERY
    ]
    path = parts.path or "/"
    if path != "/":
        path = path.rstrip("/")
    return urlunsplit(
        (parts.scheme.lower(), parts.netloc.lower(), path, urlencode(query), "")
    )


def fetch_bytes(url: str) -> bytes:
    body, _status = _safe_get(url, raise_for_status=True)
    return body


def fetch_page(url: str) -> tuple[str, str, str | None]:
    """Return extracted text, raw HTML, and an error string when the fetch failed."""

    try:
        body, status = _safe_get(url, raise_for_status=False)
    except (httpx.HTTPError, UnsafeURLError, ValueError) as exc:
        logger.warning("Fetch failed for %s: %s", url, exc)
        return "", "", _GENERIC_FETCH_ERROR
    html = body.decode("utf-8", errors="replace")
    text = extract_text(html, url)
    if status >= 400 and len(text) < 800:
        logger.warning("Fetch failed for %s: HTTP %s", url, status)
        return text, html, _GENERIC_FETCH_ERROR
    return text, html, None


def page_facts(html: str, url: str) -> tuple[str | None, str | None]:
    if not html.strip():
        return None, None
    try:
        metadata = trafilatura.extract_metadata(html, default_url=url)
    except Exception:
        return None, None
    if metadata is None:
        return None, None
    title = getattr(metadata, "title", None)
    author = getattr(metadata, "author", None)
    clean_title = title.strip() if isinstance(title, str) and title.strip() else None
    clean_author = author.strip() if isinstance(author, str) and author.strip() else None
    return clean_title, clean_author


def extract_text(html: str, url: str = "") -> str:
    if not html or not html.strip():
        return ""
    document = html
    if "<html" not in html[:800].lower():
        document = f"<html><body>{html}</body></html>"
    extracted = None
    try:
        extracted = trafilatura.extract(
            document,
            url=url or None,
            include_comments=False,
            include_tables=False,
        )
    except Exception:
        extracted = None
    if extracted and extracted.strip():
        return extracted.strip()
    return _strip_tags(html)


def _safe_get(url: str, *, raise_for_status: bool) -> tuple[bytes, int]:
    current = assert_public_http_url(url)
    with httpx.Client(
        timeout=FETCH_TIMEOUT,
        follow_redirects=False,
        headers={"User-Agent": USER_AGENT},
    ) as client:
        for _ in range(MAX_REDIRECTS + 1):
            assert_public_http_url(current)
            with client.stream("GET", current) as response:
                if response.is_redirect:
                    location = response.headers.get("location")
                    if not location:
                        raise UnsafeURLError("Redirect missing Location header.")
                    current = urljoin(str(response.url), location)
                    continue
                if raise_for_status:
                    response.raise_for_status()
                return _read_capped(response), response.status_code
    raise UnsafeURLError("Too many redirects.")


def _read_capped(response: httpx.Response) -> bytes:
    chunks: list[bytes] = []
    total = 0
    for chunk in response.iter_bytes():
        total += len(chunk)
        if total > MAX_BODY_BYTES:
            raise UnsafeURLError("Response body exceeds size limit.")
        chunks.append(chunk)
    return b"".join(chunks)


def _strip_tags(html: str) -> str:
    text = _TAG.sub(" ", html)
    return _SPACE.sub(" ", unescape(text)).strip()
