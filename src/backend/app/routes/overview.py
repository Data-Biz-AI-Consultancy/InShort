"""High-level vault overview."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_session
from app.overview import vault_overview


router = APIRouter(prefix="/api/overview", tags=["overview"])


@router.get(
    "",
    summary="Vault overview",
    description=(
        "High-level briefing for agents and the Overview UI.\n\n"
        "- `sources_total` / `sources_enabled` — subscribed feeds\n"
        "- `source_kinds` — publisher surfaces (Substack, WordPress, YouTube, Medium) "
        "inferred from `feed_url`; transport is still RSS today\n"
        "- `to_review` — unrated articles ingested within the last "
        "`stale_after_days` (default 14)\n"
        "- `stale_count` / `stale_pct` — unrated articles older than that window "
        "(computed; not a preference enum value)\n"
        "- `processed_count` / `processed_pct` — articles with a preference "
        "(signal / noise / gold)\n"
        "- `read_count` / `read_pct` — articles with `opened` true\n"
        "- Preference KPIs: signal / noise / gold counts and percents"
    ),
)
def get_overview(session: Session = Depends(get_session)) -> dict:
    return vault_overview(session)
