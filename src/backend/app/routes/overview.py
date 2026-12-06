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
        "- `to_review` — unrated articles (`preference` is null)\n"
        "- Global preference KPIs: counts and percents for signal / noise / gold"
    ),
)
def get_overview(session: Session = Depends(get_session)) -> dict:
    return vault_overview(session)
