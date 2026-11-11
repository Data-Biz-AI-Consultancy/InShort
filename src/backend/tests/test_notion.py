"""Notion failures stay failures. No live Notion call."""

import pytest

from app.notion_outcome import NotionOutcome, outcome_from_response, outcome_missing_config


def test_http_error_is_never_success():
    outcome = outcome_from_response(401, {"message": "API token is invalid."}, "body")
    assert outcome.status == "failed"
    assert outcome.status != "success"
    assert outcome.notion_url is None
    assert "invalid" in outcome.error_message.lower()


def test_missing_page_url_is_never_success():
    outcome = outcome_from_response(200, {"id": "abc"}, "body")
    assert outcome.status == "failed"
    assert outcome.notion_url is None
    assert outcome.error_message


def test_missing_config_is_never_success():
    outcome = outcome_missing_config("Source: https://example.com")
    assert outcome.status == "failed"
    assert outcome.status != "success"
    assert outcome.notion_url is None
    assert "missing" in outcome.error_message.lower()


def test_success_requires_a_url():
    outcome = outcome_from_response(
        200,
        {"url": "https://www.notion.so/InShort-page"},
        "body",
    )
    assert outcome.status == "success"
    assert outcome.notion_url == "https://www.notion.so/InShort-page"
    assert outcome.error_message is None


def test_failed_outcome_cannot_carry_a_url():
    with pytest.raises(ValueError):
        NotionOutcome(
            status="failed",
            notion_url="https://www.notion.so/nope",
            error_message="nope",
            body="body",
        )


def test_success_without_url_cannot_be_built():
    with pytest.raises(ValueError):
        NotionOutcome(status="success", notion_url=None, error_message=None, body="body")
