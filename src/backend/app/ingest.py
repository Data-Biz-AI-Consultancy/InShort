"""Button-triggered RSS refresh and one-URL capture."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

import httpx
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.capture import CaptureAssessment, assess_capture, freshness_warning
from app.errors import ConflictError, ConfigError, NotFoundError
from app.extract import canonical_url, extract_text, fetch_bytes, fetch_page, page_facts
from app.feed_parse import parse_feed
from app.feeds import ROUNDUP_FEED_URLS, SEED_SOURCES
from app.models import Article, CaptureStatus, IngestStatus, Source, SourcePriority
from app.rank import DEFAULT_SOURCE_QUALITY, source_quality_subquery
from app.serialize import iso
from app.url_safety import UnsafeURLError, assert_public_http_url

logger = logging.getLogger(__name__)
_GENERIC_REFRESH_ERROR = "Refresh failed."


def ensure_seed(session: Session) -> None:
    """Insert verified seeds only when the sources table is empty.

    Agents own the list after bootstrap; refresh must not resurrect deletes.
    """
    count = session.scalar(select(func.count()).select_from(Source)) or 0
    if count > 0:
        return
    for seed in SEED_SOURCES:
        session.add(
            Source(
                name=seed.name,
                feed_url=seed.feed_url,
                priority=seed.priority,
                enabled=True,
                ingest_status=IngestStatus.pending,
            )
        )
    session.commit()


def list_sources(session: Session) -> list[dict]:
    sources = session.scalars(select(Source).order_by(Source.id)).all()
    return [source_dict(source) for source in sources]


def add_source(
    session: Session,
    *,
    name: str,
    feed_url: str,
    priority: SourcePriority | str = SourcePriority.normal,
    enabled: bool = True,
) -> dict:
    clean_name = (name or "").strip()
    clean_url = (feed_url or "").strip()
    if not clean_name:
        raise ConfigError("name is required.")
    if not clean_url:
        raise ConfigError("feed_url is required.")
    try:
        clean_url = assert_public_http_url(clean_url)
    except UnsafeURLError as exc:
        raise ConfigError(str(exc)) from exc
    if session.scalar(select(Source.id).where(Source.feed_url == clean_url)) is not None:
        raise ConflictError("A source with this feed_url already exists.")
    if isinstance(priority, str):
        try:
            priority = SourcePriority(priority)
        except ValueError as exc:
            raise ConfigError("priority must be high or normal.") from exc
    source = Source(
        name=clean_name,
        feed_url=clean_url,
        priority=priority,
        enabled=enabled,
        ingest_status=IngestStatus.pending,
    )
    session.add(source)
    session.commit()
    session.refresh(source)
    return source_dict(source)


def delete_source(session: Session, source_id: int) -> None:
    source = session.get(Source, source_id)
    if source is None:
        raise NotFoundError("Source not found.")
    session.delete(source)
    session.commit()


def patch_source(session: Session, source_id: int, fields: dict) -> dict:
    source = session.get(Source, source_id)
    if source is None:
        raise NotFoundError("Source not found.")
    if not fields:
        raise ConfigError("At least one field is required.")
    if "name" in fields:
        clean_name = (fields["name"] or "").strip()
        if not clean_name:
            raise ConfigError("name is required.")
        source.name = clean_name
    if "priority" in fields:
        priority = fields["priority"]
        if isinstance(priority, str):
            try:
                priority = SourcePriority(priority)
            except ValueError as exc:
                raise ConfigError("priority must be high or normal.") from exc
        elif not isinstance(priority, SourcePriority):
            raise ConfigError("priority must be high or normal.")
        source.priority = priority
    if "enabled" in fields:
        source.enabled = bool(fields["enabled"])
    source.updated_at = datetime.now(timezone.utc)
    session.commit()
    session.refresh(source)
    return source_dict(source)


def source_dict(source: Source) -> dict:
    return {
        "id": source.id,
        "name": source.name,
        "feed_url": source.feed_url,
        "priority": source.priority.value if hasattr(source.priority, "value") else source.priority,
        "enabled": source.enabled,
        "ingest_status": (
            source.ingest_status.value
            if hasattr(source.ingest_status, "value")
            else source.ingest_status
        ),
        "last_fetch_at": iso(source.last_fetch_at),
        "freshness_note": source.freshness_note,
    }


def mark_sources_fetching(session: Session) -> list[int]:
    quality_sq = source_quality_subquery()
    sources = session.scalars(
        select(Source)
        .outerjoin(quality_sq, Source.id == quality_sq.c.source_id)
        .where(Source.enabled.is_(True))
        .order_by(
            case((Source.priority == SourcePriority.high, 0), else_=1),
            func.coalesce(quality_sq.c.source_quality, DEFAULT_SOURCE_QUALITY).desc(),
            Source.last_fetch_at.asc().nulls_first(),
            Source.id,
        )
    ).all()
    for source in sources:
        source.ingest_status = IngestStatus.fetching
    session.commit()
    return [source.id for source in sources]


def mark_source_fetching(session: Session, source_id: int) -> int:
    source = session.get(Source, source_id)
    if source is None:
        raise NotFoundError("Source not found.")
    if not source.enabled:
        raise ConfigError("Source is disabled.")
    source.ingest_status = IngestStatus.fetching
    session.commit()
    return source.id


def refresh_sources(session: Session) -> dict:
    ensure_seed(session)
    source_ids = mark_sources_fetching(session)
    return {"results": refresh_sources_by_ids(session, source_ids)}


def refresh_sources_by_ids(session: Session, source_ids: list[int]) -> list[dict]:
    results: list[dict] = []
    for source_id in source_ids:
        source = session.get(Source, source_id)
        if source is None or not source.enabled:
            continue
        results.append(refresh_source(session, source))
    return results


def refresh_source(session: Session, source: Source) -> dict:
    now = datetime.now(timezone.utc)
    try:
        entries = parse_feed(fetch_bytes(source.feed_url))
    except (httpx.HTTPError, UnsafeURLError, ValueError) as exc:
        logger.warning("Refresh failed for source %s: %s", source.id, exc)
        source.last_fetch_at = now
        source.freshness_note = _GENERIC_REFRESH_ERROR
        source.ingest_status = IngestStatus.failed
        session.commit()
        return _result(source, 0, 0, _GENERIC_REFRESH_ERROR)

    dated = [entry.published_at for entry in entries if entry.published_at is not None]
    source.last_fetch_at = now
    source.freshness_note = freshness_warning(max(dated) if dated else None, now=now)
    source.ingest_status = IngestStatus.ready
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
    ingest = (
        source.ingest_status.value
        if hasattr(source.ingest_status, "value")
        else source.ingest_status
    )
    return {
        "source_id": source.id,
        "name": source.name,
        "feed_url": source.feed_url,
        "priority": priority,
        "ingest_status": ingest,
        "items_seen": seen,
        "items_added": added,
        "freshness_note": source.freshness_note,
        "error": error,
    }
