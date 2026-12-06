"""Export sources and articles."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db import get_session
from app.errors import ConfigError
from app.export_data import build_export
from app.models import Preference

router = APIRouter(prefix="/api/export", tags=["export"])


@router.get(
    "",
    summary="Export vault (filtered)",
    description=(
        "Return `{sources, articles}` for agent synthesis.\n\n"
        "Optional filters AND together:\n"
        "- `min_preference` — minimum signal tier "
        "(`not_useful` < `useful` < `gold`). "
        "Example: `gold` → gold only; `useful` → useful + gold.\n"
        "- `source_id` — articles from one source only.\n"
        "- `limit` — most recent matching articles "
        "(`published_at` desc, then `id` desc).\n\n"
        "**Default** (no `min_preference`): all articles where preference is "
        "not `not_useful` (includes `useful`, `gold`, and unrated `null`)."
    ),
)
def export_all(
    min_preference: Preference | None = Query(
        default=None,
        description=(
            "Minimum preference tier to include. "
            "`gold` = gold only; `useful` = useful + gold; "
            "`not_useful` = all rated tiers. "
            "Omit for default (exclude `not_useful` only)."
        ),
        examples=["gold"],
    ),
    source_id: int | None = Query(
        default=None,
        description="Filter export articles to this source id.",
        examples=[11],
    ),
    limit: int | None = Query(
        default=None,
        ge=1,
        description="Cap to the N most recent matching articles.",
        examples=[5],
    ),
    session: Session = Depends(get_session),
) -> dict:
    try:
        return build_export(
            session,
            min_preference=min_preference,
            source_id=source_id,
            limit=limit,
        )
    except ConfigError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
