"""Button-triggered RSS refresh and one-URL capture."""

from datetime import datetime, timezone

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.capture import CaptureAssessment, assess_capture, freshness_warning
from app.extract import canonical_url, extract_text, fetch_bytes, fetch_page, page_facts
from app.feed_parse import parse_feed
from app.feeds import ROUNDUP_FEED_URLS, SEED_SOURCES
from app.models import Article, CaptureStatus, Source


def ensure_seed(session: Session) -> None:
    for seed in SEED_SOURCES:
        existing = session.scalar(select(Source).where(Source.feed_url == seed.feed_url))
        if existing is None:
            session.add(
                Source(
                    name=seed.name,
                    feed_url=seed.feed_url,
                    priority=seed.priority,
                    enabled=True,
                )
            )
    session.commit()


def refresh_sources(session: Session) -> dict:
    ensure_seed(session)
    sources = session.scalars(
        select(Source).where(Source.enabled.is_(True)).order_by(Source.id)
    ).all()
    return {"results": [refresh_source(session, source) for source in sources]}


def refresh_source(session: Session, source: Source) -> dict:
    now = datetime.now(timezone.utc)
    try:
        entries = parse_feed(fetch_bytes(source.feed_url))
    except (httpx.HTTPError, ValueError) as exc:
        source.last_fetch_at = now
        source.freshness_note = f"Refresh failed: {exc}"
        session.commit()
        return _result(source, 0, 0, str(exc))

    dated = [entry.published_at for entry in entries if entry.published_at is not None]
    source.last_fetch_at = now
    source.freshness_note = freshness_warning(max(dated) if dated else None, now=now)
    added = 0
    roundup = source.feed_url in ROUNDUP_FEED_URLS
    seen: set[str] = set()
    for entry in entries:
        if _store_entry(session, source, entry, roundup=roundup, seen=seen):
            added += 1
    session.commit()
    return _result(source, len(entries), added, None)


def ingest_url(session: Session, url: str) -> tuple[Article, bool]:
    canonical = canonical_url(url)
    existing = session.scalar(select(Article).where(Article.canonical_url == canonical))
    if existing is not None:
        return existing, False
    text, html, error = fetch_page(canonical)
    title, author = page_facts(html, canonical)
    assessment = _assessment(text, html, error)
    article = Article(
        source_id=None,
        canonical_url=canonical,
        title=title or "Untitled",
        author=author,
        published_at=None,
        extracted_text=text,
        capture_status=CaptureStatus(assessment.status),
        capture_note=assessment.note,
    )
    session.add(article)
    session.commit()
    session.refresh(article)
    return article, True


def _store_entry(session: Session, source: Source, entry, *, roundup: bool, seen: set[str]) -> bool:
    try:
        url = canonical_url(entry.url)
    except ValueError:
        return False
    if url in seen:
        return False
    seen.add(url)
    if session.scalar(select(Article.id).where(Article.canonical_url == url)) is not None:
        return False
    text = extract_text(entry.html, url)
    raw = entry.html
    # Roundups keep the newsletter body. Never collect or fetch links inside it.
    if not roundup and assess_capture(text, raw).status != "full":
        page_text, page_html, fetch_error = fetch_page(url)
        if page_text and len(page_text) > len(text):
            text, raw = page_text, page_html
        elif fetch_error and not text.strip():
            _add_article(session, source, url, entry, "", CaptureAssessment("failed", fetch_error))
            return True
    _add_article(session, source, url, entry, text, assess_capture(text, raw))
    return True


def _add_article(session, source, url, entry, text, assessment: CaptureAssessment) -> None:
    session.add(
        Article(
            source_id=source.id,
            canonical_url=url,
            title=entry.title or "Untitled",
            author=entry.author,
            published_at=entry.published_at,
            extracted_text=text,
            capture_status=CaptureStatus(assessment.status),
            capture_note=assessment.note,
        )
    )


def _assessment(text: str, raw: str, error: str | None) -> CaptureAssessment:
    if error and not text.strip():
        return CaptureAssessment("failed", error)
    assessment = assess_capture(text, raw)
    if error and assessment.status == "failed":
        return CaptureAssessment("failed", error)
    return assessment


def _result(source: Source, seen: int, added: int, error: str | None) -> dict:
    priority = source.priority.value if hasattr(source.priority, "value") else source.priority
    return {
        "source_id": source.id,
        "name": source.name,
        "feed_url": source.feed_url,
        "priority": priority,
        "items_seen": seen,
        "items_added": added,
        "freshness_note": source.freshness_note,
        "error": error,
    }
