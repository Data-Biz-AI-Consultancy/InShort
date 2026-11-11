"""Route paths the UI calls. Importing the app does not open Postgres."""

from app.main import app

EXPECTED = {
    "/health",
    "/api/ingest/refresh",
    "/api/ingest/url",
    "/api/articles",
    "/api/articles/{article_id}",
    "/api/articles/{article_id}/summarize",
    "/api/articles/{article_id}/notes",
    "/api/articles/{article_id}/messages",
    "/api/articles/{article_id}/draft",
    "/api/articles/{article_id}/notion",
    "/api/settings",
    "/api/export",
}


def test_locked_routes_are_registered():
    paths = {getattr(route, "path", None) for route in app.routes}
    missing = EXPECTED - paths
    assert not missing
