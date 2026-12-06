"""InShort API.

Startup creates tables and the singleton settings row. Reading routes live in
app.routes. Refresh is a request, not a scheduler. Primary clients are agents
and the thin CLI; Bearer API_TOKEN protects /api/* when set.
"""

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.auth import require_api_token
from app.config import get_config
from app.db import get_engine, init_db
from app.routes.articles import router as articles_router
from app.routes.export import router as export_router
from app.routes.ingest import router as ingest_router
from app.routes.settings import router as settings_router
from app.routes.sources import router as sources_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="InShort", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_config().cors_origins(),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

api_deps = [Depends(require_api_token)]
app.include_router(ingest_router, dependencies=api_deps)
app.include_router(sources_router, dependencies=api_deps)
app.include_router(articles_router, dependencies=api_deps)
app.include_router(settings_router, dependencies=api_deps)
app.include_router(export_router, dependencies=api_deps)


@app.get("/health")
def health() -> dict[str, str]:
    with get_engine().connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ok"}
