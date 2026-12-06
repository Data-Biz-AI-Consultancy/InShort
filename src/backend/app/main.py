"""InShort API.

Startup creates tables. Reading routes live in app.routes. Refresh is a
request, not a scheduler. Primary clients are agents and the thin CLI; Bearer
API_TOKEN protects /api/* when set.

Schema is sources + articles + api_keys.
"""

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.auth import require_api_token
from app.config import get_config
from app.db import get_engine, init_db
from app.routes.api_keys import router as api_keys_router
from app.routes.articles import router as articles_router
from app.routes.export import router as export_router
from app.routes.ingest import router as ingest_router
from app.routes.ollama import router as ollama_router
from app.routes.overview import router as overview_router
from app.routes.sources import router as sources_router
from app.routes.stats import router as stats_router

API_DESCRIPTION = """
Agent-first newsletter ingest API (Hermes / HTTP clients).

## Typical agent loop
1. `POST /api/sources` — add an RSS feed (`feed_url`, e.g. `https://….substack.com/feed`)
2. `POST /api/ingest/refresh` — start non-blocking fetch for all enabled sources
   (or `POST /api/ingest/refresh/{source_id}` for one source → 202)
3. Poll `GET /api/sources` until each `ingest_status` is `ready` or `failed`
4. **Triage cycle (two calls):** `GET /api/articles/triage` (full text, paginated)
   → `PATCH /api/articles/bulk` with preferences. Optional:
   `POST /api/articles/triage/summary` for an on-demand executive brief
   (optional body `ollama_api_key` or env `OLLAMA_API_KEY`; never stored).
   Optional: `POST /api/ollama/test` to probe a key (`GET /v1/models`).
5. `GET /api/overview` — high-level briefing (sources, source_kinds, to_review, KPIs)
6. `GET /api/stats` — per-source signal report (`quality` / `signal_ratio`)
7. `PATCH /api/sources/{id}` — rename / priority / enable without changing `feed_url`
8. `DELETE /api/articles/{id}` — drop an article from the queue

## Auth
When `API_TOKEN` is set, send `Authorization: Bearer <token>` on `/api/*`.
Env `API_TOKEN` and non-revoked keys from `POST /api/api-keys` both work.
`GET /health` stays open (ops only; no exception details).
`/docs` and `/openapi.json` are local/dev-only unless `EXPOSE_DOCS=1`.
"""


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


_config = get_config()
_docs = _config.docs_enabled()

app = FastAPI(
    title="InShort",
    description=API_DESCRIPTION,
    version="0.5.0",
    lifespan=lifespan,
    docs_url="/docs" if _docs else None,
    redoc_url="/redoc" if _docs else None,
    openapi_url="/openapi.json" if _docs else None,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_config.cors_origins(),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

api_deps = [Depends(require_api_token)]
app.include_router(ingest_router, dependencies=api_deps)
app.include_router(sources_router, dependencies=api_deps)
app.include_router(articles_router, dependencies=api_deps)
app.include_router(overview_router, dependencies=api_deps)
app.include_router(stats_router, dependencies=api_deps)
app.include_router(export_router, dependencies=api_deps)
app.include_router(api_keys_router, dependencies=api_deps)
app.include_router(ollama_router, dependencies=api_deps)


@app.get("/health", summary="Health check", tags=["health"])
def health() -> dict[str, str]:
    """Returns `{"status":"ok"}` when Postgres accepts connections."""
    with get_engine().connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ok"}
