"""Route paths agents and the CLI call. Importing the app does not open Postgres."""

from app.main import app

EXPECTED = {
    ("GET", "/health"),
    ("POST", "/api/ingest/refresh"),
    ("POST", "/api/ingest/refresh/{source_id}"),
    ("POST", "/api/ingest/url"),
    ("GET", "/api/sources"),
    ("POST", "/api/sources"),
    ("PATCH", "/api/sources/{source_id}"),
    ("DELETE", "/api/sources/{source_id}"),
    ("GET", "/api/articles"),
    ("GET", "/api/articles/triage"),
    ("POST", "/api/articles/triage/summary"),
    ("GET", "/api/articles/{article_id}"),
    ("PATCH", "/api/articles/bulk"),
    ("PATCH", "/api/articles/{article_id}"),
    ("DELETE", "/api/articles/{article_id}"),
    ("GET", "/api/overview"),
    ("GET", "/api/stats"),
    ("GET", "/api/export"),
    ("GET", "/api/api-keys"),
    ("POST", "/api/api-keys"),
    ("POST", "/api/api-keys/{key_id}/rotate"),
    ("POST", "/api/api-keys/{key_id}/revoke"),
    ("DELETE", "/api/api-keys/{key_id}"),
    ("POST", "/api/ollama/test"),
}


def _routes(routes) -> set[tuple[str, str]]:
    found: set[tuple[str, str]] = set()
    for route in routes:
        methods = getattr(route, "methods", None) or set()
        path = getattr(route, "path", None)
        if path:
            for method in methods:
                if method in {"GET", "POST", "PUT", "PATCH", "DELETE"}:
                    found.add((method, path))
        original = getattr(route, "original_router", None)
        if original is not None:
            found.update(_routes(original.routes))
    return found


def test_locked_routes_are_registered():
    found = _routes(app.routes)
    missing = EXPECTED - found
    assert not missing
