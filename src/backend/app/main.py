"""InShort API.

Startup creates tables and the singleton settings row. Reading routes live in
app.routes. Refresh is a request, not a scheduler.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.db import get_engine, init_db
from app.routes.articles import router as articles_router
from app.routes.export import router as export_router
from app.routes.ingest import router as ingest_router
from app.routes.settings import router as settings_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="InShort", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(ingest_router)
app.include_router(articles_router)
app.include_router(settings_router)
app.include_router(export_router)


@app.get("/health")
def health() -> dict[str, str]:
    with get_engine().connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ok"}
