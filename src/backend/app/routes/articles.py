"""Article queue and triage."""

from typing import Literal

from fastapi import APIRouter, Body, Depends, HTTPException, Path, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db import get_session
from app.errors import ConfigError, NotFoundError
from app.models import Preference
from app.reading import article_detail, delete_article, list_articles, patch_article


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
            "Agent preference label: `useful` or `not_useful`. "
            "Send `null` to clear preference and preference_at. "
            "Omit the field to leave preference unchanged."
        ),
        examples=["useful"],
    )


@router.get(
    "",
    summary="List articles",
    description=(
        "Return the reading queue for agents. "
        "Optional `preference` filter: `useful`, `not_useful`, or `none` "
        "(only articles with no preference set). "
        "Each item includes triage flags and preference state."
    ),
)
def get_articles(
    preference: Literal["useful", "not_useful", "none"] | None = Query(
        default=None,
        description=(
            "Filter by preference state. "
            "`none` = preference is null (not yet rated)."
        ),
        examples=["useful"],
    ),
    session: Session = Depends(get_session),
) -> list[dict]:
    return _call(lambda: list_articles(session, preference=preference))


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
    "/{article_id}",
    summary="Update article state (preference + triage flags)",
    description=(
        "Agent endpoint to update per-article state.\n\n"
        "**Preference (primary agent signal)**\n"
        "- `preference`: `useful` | `not_useful` | `null` (clear)\n"
        "- Setting a non-null preference also sets `preference_at` to now (UTC).\n"
        "- Clearing with `null` clears both `preference` and `preference_at`.\n\n"
        "**Independent triage flags** (booleans; do not collapse into one status)\n"
        "- `opened`, `skipped`, `save_worthy`, `share_worthy`\n\n"
        "Only fields present in the JSON body are updated. "
        "Returns the full article detail after the patch.\n\n"
        "**Examples for agents**\n"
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
            "mark_useful": {
                "summary": "Mark article useful",
                "description": "Primary agent preference signal.",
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
