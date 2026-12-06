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
        "Aggregate preference flags across the vault.\n\n"
        "**Global:** `total_articles`, `useful_pct`, `not_useful_pct` "
        "(percent of all articles, 0–100).\n\n"
        "**Per source:** `total_articles`, `useful_count`, `not_useful_count`, "
        "and `signal_ratio` (`useful_count / total_articles`). "
        "Articles with no source appear as `source_id`/`name` null."
    ),
)
def get_stats(session: Session = Depends(get_session)) -> dict:
    return vault_stats(session)
