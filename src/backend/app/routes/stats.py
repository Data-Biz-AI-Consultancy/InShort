"""Vault analytics for source signal quality."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_session
from app.stats import vault_stats


router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get(
    "",
    summary="Vault signal report",
    description=(
        "Per-source preference report (use `GET /api/overview` for the "
        "high-level briefing).\n\n"
        "**Global:** `total_articles`, `signal_pct`, `noise_pct`, "
        "`gold_count`, `gold_pct` (percent of all articles, 0–100).\n\n"
        "**Per source:** `total_articles`, `signal_count`, `noise_count`, "
        "`gold_count`, `quality` (gold-aware weighted preference mean; "
        "0.5 when unrated), and `signal_ratio` (same as `quality`). "
        "Articles with no source appear as `source_id`/`name` null."
    ),
)
def get_stats(session: Session = Depends(get_session)) -> dict:
    return vault_stats(session)
