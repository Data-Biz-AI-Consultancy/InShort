"""Parse RSS or Atom bytes. Does not fetch item pages or outbound links."""

from dataclasses import dataclass
from datetime import datetime, timezone

import feedparser


@dataclass(frozen=True)
class FeedEntry:
    url: str
    title: str
    author: str | None
    published_at: datetime | None
    html: str


def parse_feed(payload: bytes) -> list[FeedEntry]:
    parsed = feedparser.parse(payload)
    entries: list[FeedEntry] = []
    for entry in parsed.entries[:25]:
        html = ""
        content = entry.get("content") or []
        if content:
            html = content[0].get("value") or ""
        if not html:
            html = entry.get("summary") or ""
        author = entry.get("author") or None
        entries.append(
            FeedEntry(
                url=entry.get("link") or "",
                title=(entry.get("title") or "").strip(),
                author=author.strip() if isinstance(author, str) and author.strip() else None,
                published_at=_published(entry),
                html=html,
            )
        )
    if entries:
        return entries
    bozo = getattr(parsed, "bozo_exception", None)
    if bozo:
        raise ValueError(f"Feed returned no items: {bozo}")
    raise ValueError("Feed returned no items.")


def _published(entry) -> datetime | None:
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    if not parsed:
        return None
    try:
        return datetime(*parsed[:6], tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None
