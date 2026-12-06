"""Thin HTTP CLI for InShort agent workflows.

Run from src/backend::

    python -m app.cli health

Environment:

- ``INSHORT_BASE_URL`` — API base (default ``http://localhost:8010``)
- ``API_TOKEN`` or ``INSHORT_API_TOKEN`` — Bearer token for ``/api/*``
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any

import httpx

DEFAULT_BASE_URL = "http://localhost:8010"
REQUEST_TIMEOUT = 120.0


def _base_url() -> str:
    return os.environ.get("INSHORT_BASE_URL", DEFAULT_BASE_URL).rstrip("/")


def _api_token() -> str | None:
    token = os.environ.get("API_TOKEN") or os.environ.get("INSHORT_API_TOKEN")
    if token is not None and token.strip() == "":
        return None
    return token


def _auth_headers() -> dict[str, str]:
    token = _api_token()
    if not token:
        return {}
    return {"Authorization": f"Bearer {token}"}


def _emit(data: Any) -> None:
    json.dump(data, sys.stdout, indent=2, default=str)
    sys.stdout.write("\n")


def _fail(message: str) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(1)


def _request(
    method: str,
    path: str,
    *,
    json_body: dict[str, Any] | None = None,
    params: dict[str, str] | None = None,
    auth: bool = True,
) -> httpx.Response:
    headers = _auth_headers() if auth else {}
    url = f"{_base_url()}{path}"
    try:
        with httpx.Client(timeout=REQUEST_TIMEOUT) as client:
            response = client.request(
                method,
                url,
                headers=headers,
                json=json_body,
                params=params,
            )
    except httpx.RequestError as exc:
        _fail(f"request failed: {exc}")
    if response.is_error:
        body = response.text.strip()
        detail = f": {body}" if body else ""
        _fail(f"HTTP {response.status_code} {method} {path}{detail}")
    return response


def cmd_health(_args: argparse.Namespace) -> None:
    response = _request("GET", "/health", auth=False)
    _emit(response.json())


def cmd_refresh(_args: argparse.Namespace) -> None:
    response = _request("POST", "/api/ingest/refresh")
    _emit(response.json())


def cmd_refresh_source(args: argparse.Namespace) -> None:
    response = _request("POST", f"/api/ingest/refresh/{args.id}")
    _emit(response.json())


def cmd_sources(_args: argparse.Namespace) -> None:
    response = _request("GET", "/api/sources")
    _emit(response.json())


def cmd_source_add(args: argparse.Namespace) -> None:
    body = {
        "name": args.name,
        "feed_url": args.feed_url,
        "priority": args.priority,
        "enabled": not args.disabled,
    }
    response = _request("POST", "/api/sources", json_body=body)
    _emit(response.json())


def cmd_source_patch(args: argparse.Namespace) -> None:
    body: dict[str, Any] = {}
    if args.name is not None:
        body["name"] = args.name
    if args.priority is not None:
        body["priority"] = args.priority
    if args.enabled:
        body["enabled"] = True
    if args.disabled:
        body["enabled"] = False
    if not body:
        _fail("source-patch requires --name, --priority, and/or --enabled/--disabled")
    response = _request("PATCH", f"/api/sources/{args.id}", json_body=body)
    _emit(response.json())


def cmd_source_delete(args: argparse.Namespace) -> None:
    _request("DELETE", f"/api/sources/{args.id}")
    _emit({"deleted": args.id})


def cmd_articles(args: argparse.Namespace) -> None:
    params: dict[str, str] = {}
    if args.preference is not None:
        params["preference"] = args.preference
    if args.source_id is not None:
        params["source_id"] = str(args.source_id)
    if args.q is not None:
        params["q"] = args.q
    response = _request("GET", "/api/articles", params=params or None)
    _emit(response.json())


def cmd_triage(args: argparse.Namespace) -> None:
    params: dict[str, str] = {
        "limit": str(args.limit),
        "offset": str(args.offset),
    }
    if args.source_id is not None:
        params["source_id"] = str(args.source_id)
    if args.q is not None:
        params["q"] = args.q
    response = _request("GET", "/api/articles/triage", params=params)
    _emit(response.json())


def cmd_overview(_args: argparse.Namespace) -> None:
    response = _request("GET", "/api/overview")
    _emit(response.json())


def cmd_stats(_args: argparse.Namespace) -> None:
    response = _request("GET", "/api/stats")
    _emit(response.json())


def cmd_article(args: argparse.Namespace) -> None:
    response = _request("GET", f"/api/articles/{args.id}")
    _emit(response.json())


def cmd_prefer(args: argparse.Namespace) -> None:
    response = _request(
        "PATCH",
        f"/api/articles/{args.id}",
        json_body={"preference": args.preference},
    )
    _emit(response.json())


def cmd_prefer_bulk(args: argparse.Namespace) -> None:
    response = _request(
        "PATCH",
        "/api/articles/bulk",
        json_body={"ids": args.ids, "preference": args.preference},
    )
    _emit(response.json())


def cmd_article_delete(args: argparse.Namespace) -> None:
    _request("DELETE", f"/api/articles/{args.id}")
    _emit({"deleted": args.id})


def cmd_export(args: argparse.Namespace) -> None:
    params: dict[str, str] = {}
    if args.min_preference is not None:
        params["min_preference"] = args.min_preference
    if args.source_id is not None:
        params["source_id"] = str(args.source_id)
    if args.limit is not None:
        params["limit"] = str(args.limit)
    response = _request("GET", "/api/export", params=params or None)
    _emit(response.json())


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="inshort",
        description="InShort HTTP CLI (JSON on stdout).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("health", help="GET /health (no auth)")

    sub.add_parser(
        "refresh",
        help="POST /api/ingest/refresh (non-blocking; poll sources)",
    )

    refresh_source = sub.add_parser(
        "refresh-source",
        help="POST /api/ingest/refresh/{id} (selective; 202)",
    )
    refresh_source.add_argument("id", type=int, help="Source id")

    sub.add_parser("sources", help="GET /api/sources")

    source_add = sub.add_parser("source-add", help="POST /api/sources")
    source_add.add_argument("name", help="Display name")
    source_add.add_argument("feed_url", help="RSS/Atom feed URL")
    source_add.add_argument(
        "--priority",
        choices=("high", "normal"),
        default="normal",
        help="Source priority (default normal)",
    )
    source_add.add_argument(
        "--disabled",
        action="store_true",
        help="Create disabled (skipped on refresh)",
    )

    source_patch = sub.add_parser("source-patch", help="PATCH /api/sources/{id}")
    source_patch.add_argument("id", type=int, help="Source id")
    source_patch.add_argument("--name", help="Display name")
    source_patch.add_argument(
        "--priority",
        choices=("high", "normal"),
        help="Source priority",
    )
    enabled = source_patch.add_mutually_exclusive_group()
    enabled.add_argument(
        "--enabled",
        action="store_true",
        help="Enable source for refresh",
    )
    enabled.add_argument(
        "--disabled",
        action="store_true",
        help="Disable source (skipped on refresh)",
    )

    source_delete = sub.add_parser("source-delete", help="DELETE /api/sources/{id}")
    source_delete.add_argument("id", type=int, help="Source id")

    articles = sub.add_parser("articles", help="GET /api/articles")
    articles.add_argument(
        "--preference",
        choices=("signal", "gold", "noise", "none"),
        help="Filter by agent preference",
    )
    articles.add_argument(
        "--source-id",
        type=int,
        help="Filter by source id",
    )
    articles.add_argument(
        "--q",
        help="Substring search on title or extracted_text",
    )

    triage = sub.add_parser(
        "triage",
        help="GET /api/articles/triage (unrated + full text)",
    )
    triage.add_argument("--source-id", type=int, help="Filter by source id")
    triage.add_argument("--q", help="Substring search on title or extracted_text")
    triage.add_argument("--limit", type=int, default=20, help="Page size (default 20)")
    triage.add_argument("--offset", type=int, default=0, help="Skip N (default 0)")

    sub.add_parser("overview", help="GET /api/overview (high-level briefing)")
    sub.add_parser("stats", help="GET /api/stats (per-source signal report)")

    article = sub.add_parser("article", help="GET /api/articles/{id}")
    article.add_argument("id", type=int, help="Article id")

    prefer = sub.add_parser("prefer", help="PATCH /api/articles/{id} preference")
    prefer.add_argument("id", type=int, help="Article id")
    prefer.add_argument(
        "preference",
        choices=("signal", "gold", "noise"),
        help="Agent preference (noise < signal < gold)",
    )

    prefer_bulk = sub.add_parser(
        "prefer-bulk",
        help="PATCH /api/articles/bulk preference",
    )
    prefer_bulk.add_argument(
        "ids",
        nargs="+",
        type=int,
        help="Article ids",
    )
    prefer_bulk.add_argument(
        "preference",
        choices=("signal", "gold", "noise"),
        help="Agent preference (noise < signal < gold)",
    )

    article_delete = sub.add_parser("article-delete", help="DELETE /api/articles/{id}")
    article_delete.add_argument("id", type=int, help="Article id")

    export = sub.add_parser("export", help="GET /api/export (filtered vault dump)")
    export.add_argument(
        "--min-preference",
        choices=("noise", "signal", "gold"),
        help="Minimum preference tier (gold = gold only; signal = signal+gold)",
    )
    export.add_argument("--source-id", type=int, help="Filter by source id")
    export.add_argument(
        "--limit",
        type=int,
        help="Cap to N most recent matching articles",
    )

    return parser


def main(argv: list[str] | None = None) -> None:
    parser = _build_parser()
    args = parser.parse_args(argv)

    handlers = {
        "health": cmd_health,
        "refresh": cmd_refresh,
        "refresh-source": cmd_refresh_source,
        "sources": cmd_sources,
        "source-add": cmd_source_add,
        "source-patch": cmd_source_patch,
        "source-delete": cmd_source_delete,
        "articles": cmd_articles,
        "triage": cmd_triage,
        "overview": cmd_overview,
        "stats": cmd_stats,
        "article": cmd_article,
        "prefer": cmd_prefer,
        "prefer-bulk": cmd_prefer_bulk,
        "article-delete": cmd_article_delete,
        "export": cmd_export,
    }
    handlers[args.command](args)


if __name__ == "__main__":
    main()
