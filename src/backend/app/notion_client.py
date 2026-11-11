"""Create one Notion page. HTTP failures stay failed outcomes."""

import re

import httpx

from app.notion_outcome import (
    NotionOutcome,
    outcome_from_exception,
    outcome_from_response,
    outcome_missing_config,
)

NOTION_VERSION = "2022-06-28"
NOTION_TIMEOUT = 30.0


def compose_body(url: str, summary: str, notes: list[str]) -> str:
    note_text = "\n\n".join(note.strip() for note in notes if note and note.strip())
    summary_text = summary.strip() if summary and summary.strip() else "(none)"
    return (
        f"Source: {url}\n\n"
        f"Summary:\n{summary_text}\n\n"
        f"Personal notes:\n{note_text or '(none)'}"
    )


def save_page(*, token: str, database_id: str, title: str, body: str) -> NotionOutcome:
    if not token.strip() or not database_id.strip():
        return outcome_missing_config(body)
    headers = {
        "Authorization": f"Bearer {token.strip()}",
        "Notion-Version": NOTION_VERSION,
        "Content-Type": "application/json",
    }
    database = normalize_database_id(database_id)
    try:
        schema = httpx.get(
            f"https://api.notion.com/v1/databases/{database}",
            headers=headers,
            timeout=NOTION_TIMEOUT,
        )
    except httpx.HTTPError as exc:
        return outcome_from_exception(exc, body)
    schema_payload = _json(schema)
    if schema.status_code < 200 or schema.status_code >= 300:
        return outcome_from_response(schema.status_code, schema_payload, body)
    title_name = _title_property(schema_payload)
    if not title_name:
        return NotionOutcome(
            status="failed",
            notion_url=None,
            error_message="Notion database has no title property.",
            body=body,
        )
    page = {
        "parent": {"database_id": database},
        "properties": {
            title_name: {
                "title": [
                    {
                        "type": "text",
                        "text": {"content": (title or "Untitled")[:1800] or "Untitled"},
                    }
                ]
            }
        },
        "children": _blocks(body),
    }
    try:
        created = httpx.post(
            "https://api.notion.com/v1/pages",
            headers=headers,
            json=page,
            timeout=NOTION_TIMEOUT,
        )
    except httpx.HTTPError as exc:
        return outcome_from_exception(exc, body)
    return outcome_from_response(created.status_code, _json(created), body)


def normalize_database_id(value: str) -> str:
    path = value.strip().split("?", 1)[0]
    hex_only = re.sub(r"[^0-9a-fA-F]", "", path)
    if len(hex_only) < 32:
        return value.strip()
    raw = hex_only[-32:].lower()
    return f"{raw[0:8]}-{raw[8:12]}-{raw[12:16]}-{raw[16:20]}-{raw[20:32]}"


def _title_property(payload: dict) -> str | None:
    properties = payload.get("properties")
    if not isinstance(properties, dict):
        return None
    for name, prop in properties.items():
        if isinstance(prop, dict) and prop.get("type") == "title":
            return name
    return None


def _blocks(body: str) -> list[dict]:
    text = body or ""
    chunks = [text[index : index + 1800] for index in range(0, len(text), 1800)] or [""]
    return [
        {
            "object": "block",
            "type": "paragraph",
            "paragraph": {"rich_text": [{"type": "text", "text": {"content": chunk}}]},
        }
        for chunk in chunks[:80]
    ]


def _json(response: httpx.Response) -> dict:
    try:
        payload = response.json()
    except ValueError:
        return {"message": response.text[:500]}
    if isinstance(payload, dict):
        return payload
    return {"message": "Notion returned a response that was not an object."}
