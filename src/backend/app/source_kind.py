"""Classify source feed URLs into publisher kinds (Substack, YouTube, …).

Transport is still RSS for these today; Overview groups by publisher surface.
"""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse


@dataclass(frozen=True)
class SourceKind:
    id: str
    label: str


# Display order for Overview. `other` is appended only when needed.
KIND_SUBSTACK = SourceKind("substack", "Substack")
KIND_WORDPRESS = SourceKind("wordpress", "WordPress")
KIND_YOUTUBE = SourceKind("youtube", "YouTube")
KIND_MEDIUM = SourceKind("medium", "Medium")
KIND_BEEHIIV = SourceKind("beehiiv", "Beehiiv")
KIND_GHOST = SourceKind("ghost", "Ghost")

KNOWN_SOURCE_KINDS: tuple[SourceKind, ...] = (
    KIND_SUBSTACK,
    KIND_WORDPRESS,
    KIND_YOUTUBE,
    KIND_MEDIUM,
    KIND_BEEHIIV,
    KIND_GHOST,
)

OTHER_KIND = SourceKind("other", "Other")


def classify_feed_url(feed_url: str) -> SourceKind:
    """Map a feed URL to a known publisher kind, else Other."""
    raw = (feed_url or "").strip()
    if not raw:
        return OTHER_KIND
    parsed = urlparse(raw if "://" in raw else f"https://{raw}")
    host = (parsed.hostname or "").lower()
    path = (parsed.path or "").lower()
    query = (parsed.query or "").lower()

    if host == "substack.com" or host.endswith(".substack.com"):
        return KIND_SUBSTACK
    if (
        host == "wordpress.com"
        or host.endswith(".wordpress.com")
        or host.endswith(".wp.com")
        or "wordpress.com" in host
    ):
        return KIND_WORDPRESS
    if (
        host in {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"}
        or host.endswith(".youtube.com")
    ):
        return KIND_YOUTUBE
    if host in {"medium.com", "www.medium.com"} or host.endswith(".medium.com"):
        return KIND_MEDIUM
    if "towardsdatascience.com" in host:
        return KIND_MEDIUM
    if host == "beehiiv.com" or host.endswith(".beehiiv.com"):
        return KIND_BEEHIIV
    if host.endswith(".ghost.io") or host == "ghost.io":
        return KIND_GHOST
    # Common self-hosted WordPress feed shapes (still RSS under the hood).
    if path.rstrip("/").endswith("/feed") or "feed=rss" in query or "feed=rss2" in query:
        return KIND_WORDPRESS
    return OTHER_KIND


def kind_counts(feed_urls: list[str]) -> list[dict]:
    """Return Overview rows: known kinds (always) plus Other when present."""
    totals: dict[str, int] = {kind.id: 0 for kind in KNOWN_SOURCE_KINDS}
    totals[OTHER_KIND.id] = 0
    labels = {kind.id: kind.label for kind in KNOWN_SOURCE_KINDS}
    labels[OTHER_KIND.id] = OTHER_KIND.label

    for url in feed_urls:
        kind = classify_feed_url(url)
        totals[kind.id] = totals.get(kind.id, 0) + 1

    rows: list[dict] = []
    for kind in KNOWN_SOURCE_KINDS:
        rows.append(
            {
                "id": kind.id,
                "label": kind.label,
                "source_count": totals[kind.id],
            }
        )
    if totals[OTHER_KIND.id] > 0:
        rows.append(
            {
                "id": OTHER_KIND.id,
                "label": OTHER_KIND.label,
                "source_count": totals[OTHER_KIND.id],
            }
        )
    return rows
