"""Route paths the UI calls. Importing the app does not open Postgres."""

from app.main import app

EXPECTED = {
    ("GET", "/health"),
    ("POST", "/api/ingest/refresh"),
    ("POST", "/api/ingest/url"),
    ("GET", "/api/sources"),
    ("GET", "/api/articles"),
    ("GET", "/api/articles/{article_id}"),
    ("PATCH", "/api/articles/{article_id}"),
    ("POST", "/api/articles/{article_id}/summarize"),
    ("PUT", "/api/articles/{article_id}/notes"),
    ("GET", "/api/articles/{article_id}/messages"),
    ("POST", "/api/articles/{article_id}/messages"),
    ("POST", "/api/articles/{article_id}/draft"),
    ("PUT", "/api/articles/{article_id}/draft"),
    ("POST", "/api/articles/{article_id}/notion"),
    ("GET", "/api/settings"),
    ("PUT", "/api/settings"),
    ("GET", "/api/export"),
}


def _routes(routes) -> set[tuple[str, str]]:
    found: set[tuple[str, str]] = set()
    for route in routes:
        methods = getattr(route, "methods", None) or set()
        path = getattr(route, "path", None)
        if path:
            for method in methods:
                if method in {"GET", "POST", "PUT", "PATCH"}:
                    found.add((method, path))
        original = getattr(route, "original_router", None)
        if original is not None:
            found.update(_routes(original.routes))
    return found


def test_locked_routes_are_registered():
    found = _routes(app.routes)
    missing = EXPECTED - found
    assert not missing
