"""Article list and triage."""

from typing import Literal

from fastapi import APIRouter, Body, Depends, HTTPException, Path, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db import get_session
from app.errors import ConfigError, NotFoundError, ServiceUnavailableError, UpstreamError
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
from app.triage_summary import (
    TRIAGE_SUMMARY_LIMIT_DEFAULT,
    TRIAGE_SUMMARY_LIMIT_MAX,
    generate_triage_summary,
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
            "Agent preference label: `noise`, `signal`, or `gold`. "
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


class TriageSummaryIn(BaseModel):
    """Optional filters for on-demand executive summary of the unrated queue."""

    limit: int | None = Field(
        default=None,
        ge=1,
        le=TRIAGE_SUMMARY_LIMIT_MAX,
        description=(
            f"Max articles sent to the model (default {TRIAGE_SUMMARY_LIMIT_DEFAULT}, "
            f"max {TRIAGE_SUMMARY_LIMIT_MAX})."
        ),
        examples=[20],
    )
    source_id: int | None = Field(
        default=None,
        description="Filter to articles from this source id.",
        examples=[1],
    )
    q: str | None = Field(
        default=None,
        min_length=1,
        description="Case-insensitive substring match on title or extracted_text.",
        examples=["documentation"],
    )
    ollama_api_key: str | None = Field(
        default=None,
        min_length=1,
        description=(
            "Optional Ollama Cloud API key for this request only; never stored or "
            "returned. When omitted, the server uses `OLLAMA_API_KEY` from the environment."
        ),
        json_schema_extra={"writeOnly": True},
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
            "Required preference: `noise`, `signal`, or `gold` "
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
    preference: Literal["signal", "gold", "noise", "none"] | None = Query(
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


@router.post(
    "/triage/summary",
    summary="Executive summary of unrated triage queue",
    description=(
        "Generate an on-demand executive brief for the current unrated queue "
        "(`preference` is null), using Ollama Cloud. Respects the same optional "
        "`source_id` and `q` filters as `GET /api/articles/triage`. "
        "Sends up to `limit` articles (title + excerpt) to the model; nothing "
        "is stored in the database.\n\n"
        "Requires an Ollama API key: optional body field `ollama_api_key` for this "
        "request, else server env `OLLAMA_API_KEY`. Returns 503 when neither is set."
    ),
    responses={
        200: {
            "description": "Ephemeral summary plus article ids included in the prompt.",
        },
        400: {"description": "Invalid limit or filters."},
        502: {"description": "Ollama Cloud error."},
        503: {"description": "OLLAMA_API_KEY not configured."},
    },
)
def post_triage_summary(
    payload: TriageSummaryIn | None = Body(default=None),
    session: Session = Depends(get_session),
) -> dict:
    body = payload or TriageSummaryIn()
    limit = body.limit if body.limit is not None else TRIAGE_SUMMARY_LIMIT_DEFAULT
    return _call(
        lambda: generate_triage_summary(
            session,
            source_id=body.source_id,
            q=body.q,
            limit=limit,
            ollama_api_key=body.ollama_api_key,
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
            "mark_signal": {
                "summary": "Mark several signal",
                "value": {"ids": [1, 2, 3], "preference": "signal"},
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
        "- `preference`: `noise` | `signal` | `gold` | `null` (clear)\n"
        "- `noise` = low signal; `signal` = keep; `gold` = highest signal.\n"
        "- Setting a non-null preference also sets `preference_at` to now (UTC).\n"
        "- Clearing with `null` clears both `preference` and `preference_at`.\n\n"
        "**Independent triage flags** (booleans; do not collapse into one status)\n"
        "- `opened`, `skipped`, `save_worthy`, `share_worthy`\n\n"
        "Only fields present in the JSON body are updated. "
        "Returns the full article detail after the patch.\n\n"
        "**Examples for agents**\n"
        "- Mark gold: `{\"preference\": \"gold\"}`\n"
        "- Mark signal: `{\"preference\": \"signal\"}`\n"
        "- Mark noise and skip: `{\"preference\": \"noise\", \"skipped\": true}`\n"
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
            "mark_signal": {
                "summary": "Mark article signal",
                "description": "General keep-for-context signal.",
                "value": {"preference": "signal"},
            },
            "mark_noise_and_skip": {
                "summary": "Mark noise and skip",
                "value": {"preference": "noise", "skipped": True},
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
    except ServiceUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except UpstreamError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
