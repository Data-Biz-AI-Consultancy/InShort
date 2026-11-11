"""Capture status and freshness. No network."""

from datetime import datetime, timedelta, timezone

from app.capture import STALE_DAYS, assess_capture, freshness_warning


def test_empty_extract_is_failed():
    result = assess_capture("  \n")
    assert result.status == "failed"
    assert result.note


def test_short_paywall_is_failed():
    result = assess_capture("Subscribe to continue reading this post.")
    assert result.status == "failed"


def test_paywall_preview_is_partial():
    preview = "This post is for paid subscribers. " + ("context " * 40)
    result = assess_capture(preview)
    assert result.status == "partial"
    assert "incomplete" in result.note.lower() or "paywall" in result.note.lower()


def test_thin_extract_is_partial():
    result = assess_capture("x" * 400)
    assert result.status == "partial"


def test_long_extract_is_full():
    result = assess_capture("word " * 200)
    assert result.status == "full"
    assert result.note == ""


def test_paywall_language_in_raw_html_marks_partial_or_failed():
    partial = assess_capture("x" * 900, raw="Please upgrade to paid to see the rest.")
    assert partial.status == "partial"
    failed = assess_capture("short stub", raw="Members only.")
    assert failed.status == "failed"


def test_obviously_old_feed_gets_a_freshness_warning():
    now = datetime(2026, 11, 11, tzinfo=timezone.utc)
    newest = now - timedelta(days=STALE_DAYS + 1)
    note = freshness_warning(newest, now=now)
    assert note is not None
    assert "days old" in note


def test_recent_feed_has_no_freshness_warning():
    now = datetime(2026, 11, 11, tzinfo=timezone.utc)
    newest = now - timedelta(days=20)
    assert freshness_warning(newest, now=now) is None
    assert freshness_warning(None, now=now) is None
