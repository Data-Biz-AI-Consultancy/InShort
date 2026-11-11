"""Notion save results. A failure cannot be represented as success."""

from dataclasses import dataclass


@dataclass(frozen=True)
class NotionOutcome:
    status: str
    notion_url: str | None
    error_message: str | None
    body: str

    def __post_init__(self) -> None:
        if self.status == "success":
            if not self.notion_url or self.error_message:
                raise ValueError("A successful Notion save requires a URL and no error.")
            return
        if self.status != "failed":
            raise ValueError("Notion status must be success or failed.")
        if self.notion_url or not self.error_message:
            raise ValueError("A failed Notion save requires an error and no URL.")


def outcome_missing_config(body: str) -> NotionOutcome:
    return NotionOutcome(
        status="failed",
        notion_url=None,
        error_message="Notion token or database id is missing.",
        body=body,
    )


def outcome_from_response(status_code: int, payload: dict, body: str) -> NotionOutcome:
    if status_code < 200 or status_code >= 300:
        message = _error_text(payload) or f"Notion HTTP {status_code}"
        return NotionOutcome(
            status="failed",
            notion_url=None,
            error_message=message,
            body=body,
        )
    url = payload.get("url")
    if not isinstance(url, str) or not url.strip():
        return NotionOutcome(
            status="failed",
            notion_url=None,
            error_message="Notion did not return a page URL.",
            body=body,
        )
    return NotionOutcome(
        status="success",
        notion_url=url.strip(),
        error_message=None,
        body=body,
    )


def outcome_from_exception(exc: Exception, body: str) -> NotionOutcome:
    return NotionOutcome(
        status="failed",
        notion_url=None,
        error_message=f"Notion request failed: {exc}",
        body=body,
    )


def _error_text(payload: dict) -> str:
    message = payload.get("message") or payload.get("error") or ""
    if isinstance(message, dict):
        message = message.get("message") or ""
    return str(message).strip()
