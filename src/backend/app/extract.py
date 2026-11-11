"""Fetch a page or feed and turn HTML into text. Does not follow extra links."""

import re
from html import unescape
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import httpx
import trafilatura

USER_AGENT = "InShortPilot/0.1"
FETCH_TIMEOUT = 20.0
_DROP_QUERY = {"fbclid", "gclid", "mc_cid", "mc_eid"}
_TAG = re.compile(r"<[^>]+>")
_SPACE = re.compile(r"\s+")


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
    with httpx.Client(
        timeout=FETCH_TIMEOUT,
        follow_redirects=True,
        headers={"User-Agent": USER_AGENT},
    ) as client:
        response = client.get(url)
        response.raise_for_status()
        return response.content


def fetch_page(url: str) -> tuple[str, str, str | None]:
    """Return extracted text, raw HTML, and an error string when the fetch failed."""

    try:
        with httpx.Client(
            timeout=FETCH_TIMEOUT,
            follow_redirects=True,
            headers={"User-Agent": USER_AGENT},
        ) as client:
            response = client.get(url)
    except httpx.HTTPError as exc:
        return "", "", f"Fetch failed: {exc}"
    html = response.text or ""
    text = extract_text(html, url)
    if response.status_code >= 400 and len(text) < 800:
        return text, html, f"Fetch failed: HTTP {response.status_code}"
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


def _strip_tags(html: str) -> str:
    text = _TAG.sub(" ", html)
    return _SPACE.sub(" ", unescape(text)).strip()
