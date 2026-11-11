"""Capture-status and freshness rules. No network and no database."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

THIN_FAILED = 200
FULL_MIN = 800
STALE_DAYS = 90

_PAYWALL_PHRASES = (
    "this post is for paid subscribers",
    "this post is for subscribers",
    "for paid subscribers",
    "subscribe to continue",
    "subscribe to read",
    "subscribe to unlock",
    "sign in to read",
    "log in to continue",
    "members only",
    "already a subscriber",
    "upgrade to paid",
    "paid subscribers only",
    "to continue reading",
)


@dataclass(frozen=True)
class CaptureAssessment:
    status: str
    note: str


def assess_capture(text: str, raw: str = "") -> CaptureAssessment:
    """Classify extracted text as full, partial, or failed.

    Paywall language and very short extracts are partial or failed.
    A long extract with no paywall language is full.
    """

    readable = " ".join((text or "").split())
    length = len(readable)
    paywalled = _paywalled(readable) or _paywalled(raw or "")
    if length < THIN_FAILED:
        if paywalled:
            return CaptureAssessment(
                "failed",
                "Paywall blocked the article and the extract is too thin to read.",
            )
        if length == 0:
            return CaptureAssessment("failed", "No article text captured.")
        return CaptureAssessment("failed", "Extract is too thin to read.")
    if paywalled:
        return CaptureAssessment(
            "partial",
            "Paywall or subscriber gate left an incomplete extract.",
        )
    if length < FULL_MIN:
        return CaptureAssessment("partial", "Extract is thinner than a full article.")
    return CaptureAssessment("full", "")


def freshness_warning(newest: datetime | None, *, now: datetime) -> str | None:
    """Warn when the newest dated item is obviously old. Undated feeds stay quiet."""

    if newest is None:
        return None
    newest_utc = _as_utc(newest)
    now_utc = _as_utc(now)
    if now_utc - newest_utc >= timedelta(days=STALE_DAYS):
        return (
            f"Newest item is from {newest_utc.date().isoformat()}, "
            f"which is more than {STALE_DAYS} days old."
        )
    return None


def _paywalled(text: str) -> bool:
    folded = " ".join(text.split()).lower()
    return any(phrase in folded for phrase in _PAYWALL_PHRASES)


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
