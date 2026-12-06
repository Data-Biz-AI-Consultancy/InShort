"""Article list and triage."""

from typing import Literal

from fastapi import APIRouter, Body, Depends, HTTPException, Path, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db import get_session
from app.errors import ConfigError, NotFoundError
from app.models import Preference
from app.reading import (
    TRIAGE_LIMIT_DEFAULT,
    TRIAGE_LIMIT_MAX,
    article_detail,
    bulk_set_preference,
    delete_article,
    list_articles,
    list_triage_articles,
    patch_article,
)


router = APIRouter(prefix="/api/articles", tags=["articles"])


class ArticlePatch(BaseModel):
    """Partial update of per-article agent/user state.

    Omit a field to leave it unchanged. Send JSON ``null`` for ``preference``
    to clear both ``preference`` and ``preference_at``.
    """

    opened: bool | None = Field(
        default=None,
        description="Whether the article was opened/read.",
        examples=[True],
    )
    skipped: bool | None = Field(
        default=None,
        description="Whether the article was skipped in the queue.",
        examples=[False],
    )
    save_worthy: bool | None = Field(
        default=None,
        description="Whether the article is worth saving for later.",
        examples=[True],
    )
    share_worthy: bool | None = Field(
        default=None,
        description="Whether the article is worth sharing or drafting from.",
        examples=[False],
    )
    preference: Preference | None = Field(
        default=None,
        description=(
            "Agent preference label: `not_useful`, `useful`, or `gold`. "
            "Send `null` to clear preference and preference_at. "
            "Omit the field to leave preference unchanged."
        ),
        examples=["gold"],
    )
    ai_score: float | None = Field(
        default=None,
        ge=0,
        le=1,
        description=(
            "Hermes queue score 0..1; overrides source_quality in rank order. "
            "Send `null` to clear ai_score and ai_scored_at."
        ),
        examples=[0.92],
    )


class BulkPreferenceIn(BaseModel):
    """Bulk preference update for many articles in one request."""

    ids: list[int] = Field(
        min_length=1,
        max_length=500,
        description="Article ids to update (missing ids are skipped).",
        examples=[[1, 2, 3]],
    )
    preference: Preference = Field(
        description=(
            "Required preference: `not_useful`, `useful`, or `gold` "
            "(no clear-null)."
        ),
        examples=["gold"],
    )


@router.get(
    "",
    summary="List articles",
    description=(
        "Return the reading queue for agents. "
        "Optional filters AND together: `preference`, `source_id`, and `q` "
        "(case-insensitive substring on title or extracted_text). "
        "Each item includes triage flags and preference state."
    ),
)
def get_articles(
    preference: Literal["useful", "gold", "not_useful", "none"] | None = Query(
        default=None,
        description=(
            "Filter by preference state. "
            "`none` = preference is null (not yet rated)."
        ),
        examples=["gold"],
    ),
    source_id: int | None = Query(
        default=None,
        description="Filter to articles from this source id.",
        examples=[1],
    ),
    q: str | None = Query(
        default=None,
        min_length=1,
        description="Case-insensitive substring match on title or extracted_text.",
        examples=["documentation"],
    ),
    session: Session = Depends(get_session),
) -> list[dict]:
    return _call(
        lambda: list_articles(
            session,
            preference=preference,
            source_id=source_id,
            q=q,
        )
    )


@router.get(
    "/triage",
    summary="Triage feed (unrated, full text)",
    description=(
        "Return unrated articles (`preference` is null) with full detail "
        "including `extracted_text`, so agents can evaluate the queue in one "
        "request then `PATCH /api/articles/bulk`.\n\n"
        "Optional filters AND together: `source_id`, `q` "
        "(same semantics as `GET /api/articles`). "
        "Paginate with `limit` (default 20, max 100) and `offset`."
    ),
)
def get_triage(
    source_id: int | None = Query(
        default=None,
        description="Filter to articles from this source id.",
        examples=[1],
    ),
    q: str | None = Query(
        default=None,
        min_length=1,
        description="Case-insensitive substring match on title or extracted_text.",
        examples=["documentation"],
    ),
    limit: int = Query(
        default=TRIAGE_LIMIT_DEFAULT,
        ge=1,
        le=TRIAGE_LIMIT_MAX,
        description=f"Page size (1–{TRIAGE_LIMIT_MAX}).",
        examples=[20],
    ),
    offset: int = Query(
        default=0,
        ge=0,
        description="Number of unrated articles to skip.",
        examples=[0],
    ),
    session: Session = Depends(get_session),
) -> list[dict]:
    return _call(
        lambda: list_triage_articles(
            session,
            source_id=source_id,
            q=q,
            limit=limit,
            offset=offset,
        )
    )


@router.get(
    "/{article_id}",
    summary="Get article detail",
    description=(
        "Full article for agents: list fields plus `canonical_url`, `author`, "
        "and `extracted_text`, including current triage flags and preference."
    ),
)
def get_article(
    article_id: int = Path(description="Article id from GET /api/articles."),
    session: Session = Depends(get_session),
) -> dict:
    return _call(lambda: article_detail(session, article_id))


@router.patch(
    "/bulk",
    summary="Bulk-set article preference",
    description=(
        "Set `preference` on many articles in one UPDATE. "
        "Missing ids are skipped; response `updated` is the matched row count. "
        "Always sets `preference_at` to now (UTC). Cap 500 ids. "
        "Empty `ids` is rejected."
    ),
    responses={
        200: {"description": "`{\"updated\": N}` matched row count."},
        400: {"description": "Empty ids or invalid payload."},
    },
)
def patch_bulk(
    payload: BulkPreferenceIn = Body(
        openapi_examples={
            "mark_useful": {
                "summary": "Mark several useful",
                "value": {"ids": [1, 2, 3], "preference": "useful"},
            },
            "mark_gold": {
                "summary": "Mark several gold",
                "value": {"ids": [1, 2], "preference": "gold"},
            },
        },
    ),
    session: Session = Depends(get_session),
) -> dict:
    updated = _call(
        lambda: bulk_set_preference(session, payload.ids, payload.preference)
    )
    return {"updated": updated}


@router.patch(
    "/{article_id}",
    summary="Update article state (preference + triage flags)",
    description=(
        "Agent endpoint to update per-article state.\n\n"
        "**Hermes rank score**\n"
        "- `ai_score`: 0..1 float or `null` (clear); sets `ai_scored_at` when set.\n"
        "- List/triage order: source priority → `coalesce(ai_score, source_quality)` "
        "→ `published_at`.\n\n"
        "**Preference (primary agent signal, tiered)**\n"
        "- `preference`: `not_useful` | `useful` | `gold` | `null` (clear)\n"
        "- `not_useful` = noise; `useful` = keep; `gold` = highest signal.\n"
        "- Setting a non-null preference also sets `preference_at` to now (UTC).\n"
        "- Clearing with `null` clears both `preference` and `preference_at`.\n\n"
        "**Independent triage flags** (booleans; do not collapse into one status)\n"
        "- `opened`, `skipped`, `save_worthy`, `share_worthy`\n\n"
        "Only fields present in the JSON body are updated. "
        "Returns the full article detail after the patch.\n\n"
        "**Examples for agents**\n"
        "- Mark gold: `{\"preference\": \"gold\"}`\n"
        "- Mark useful: `{\"preference\": \"useful\"}`\n"
        "- Mark not useful and skip: `{\"preference\": \"not_useful\", \"skipped\": true}`\n"
        "- Clear preference: `{\"preference\": null}`\n"
        "- Opened only: `{\"opened\": true}`"
    ),
    responses={
        200: {
            "description": "Updated article detail including preference and flags.",
        },
        400: {"description": "Invalid preference or patch payload."},
        404: {"description": "Article not found."},
    },
)
def patch_flags(
    article_id: int = Path(description="Article id to update."),
    payload: ArticlePatch = Body(
        openapi_examples={
            "mark_gold": {
                "summary": "Mark article gold",
                "description": "Highest-signal preference for synthesis priority.",
                "value": {"preference": "gold"},
            },
            "mark_useful": {
                "summary": "Mark article useful",
                "description": "General keep-for-context signal.",
                "value": {"preference": "useful"},
            },
            "mark_not_useful_and_skip": {
                "summary": "Mark not useful and skip",
                "value": {"preference": "not_useful", "skipped": True},
            },
            "clear_preference": {
                "summary": "Clear preference",
                "description": "JSON null clears preference and preference_at.",
                "value": {"preference": None},
            },
            "triage_opened_save": {
                "summary": "Opened + save worthy",
                "value": {"opened": True, "save_worthy": True},
            },
        },
    ),
    session: Session = Depends(get_session),
) -> dict:
    fields = payload.model_dump(exclude_unset=True)
    return _call(lambda: patch_article(session, article_id, fields))


@router.delete(
    "/{article_id}",
    status_code=204,
    summary="Delete article",
    description="Permanently removes the article row. Missing ids return 404.",
)
def remove_article(
    article_id: int = Path(description="Article id from GET /api/articles."),
    session: Session = Depends(get_session),
) -> None:
    _call(lambda: delete_article(session, article_id))


def _call(fn):

    try:
        return fn()
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ConfigError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
