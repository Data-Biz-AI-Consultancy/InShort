# InShort

Local, single-user newsletter workbench. Postgres, a FastAPI reading API, and Next.js pages for the queue, article workspace, and settings.

One database is one local user. Ollama and Notion credentials are stored in Postgres from Settings. They are not in [.env.example](.env.example).

## Agent-first online MVP

The same API also targets an **agent-first online pilot**: Hermes agents and the thin HTTP CLI are the primary clients. The Next.js UI remains optional for local use.

| Piece | Role |
| --- | --- |
| Hetzner **CAX11** (Ubuntu **ARM64**) | One VM runs `docker compose up` for **api** + **postgres** only |
| Bearer token | `Authorization: Bearer <API_TOKEN>` on every `/api/*` route; `GET /health` stays open |
| [src/backend/app/cli.py](src/backend/app/cli.py) | JSON CLI over HTTP — [scripts/inshort](scripts/inshort) wrapper from repo root |

Deploy secrets (`DATABASE_URL`, `API_TOKEN`, etc.) live in the server environment or compose env files. They are not committed. One Postgres database is still one tenant; another user is another database, not a `user_id` column.

### CLI

From `src/backend` (after `pip install -r requirements.txt`):

```bash
export INSHORT_BASE_URL=http://localhost:8010   # default
export API_TOKEN=your-token                     # or INSHORT_API_TOKEN

python -m app.cli health
python -m app.cli refresh
python -m app.cli sources
python -m app.cli articles
python -m app.cli articles --preference useful
python -m app.cli article 42
python -m app.cli prefer 42 useful
```

Or from the repo root: `./scripts/inshort health` (requires the backend venv’s `python` on `PATH`, or adjust the shebang).

Commands print JSON to stdout and exit non-zero on HTTP or transport errors. After `refresh`, poll `sources` until `ingest_status` settles (`pending`, `fetching`, `ready`, or `failed`).

## Run locally

Python 3.11 or newer is required. Docker runs Postgres. The API listens on port `8010`. The web app listens on port `3000`.

```bash
cp .env.example .env
docker compose up -d
```

Postgres is the official `postgres:18.6` image from [docker-compose.yml](docker-compose.yml). `pgvector` is not enabled. Startup uses `create_all` only — it does not alter existing tables. A local volume created before `ingest_status` / `preference` needs a fresh volume (or a manual `ALTER`) before the new columns exist.

```bash
cd src/backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8010
```

`GET http://localhost:8010/health` returns `{"status":"ok"}` when Postgres is up. Startup creates the tables and a single empty settings row.

```bash
cd src/frontend
npm install
npm run dev
```

Open `http://localhost:3000` for the reading queue, `http://localhost:3000/settings` for settings, and `http://localhost:3000/articles/1` for an article once the queue has items.

## Layout

- [src/backend/app/models.py](src/backend/app/models.py) — `sources`, `articles`, `summaries`, `notes`, `messages`, `drafts`, `notion_saves`, `settings`
- [src/backend/app/main.py](src/backend/app/main.py) — health check and the reading API
- [src/backend/app/cli.py](src/backend/app/cli.py) — agent/operator HTTP CLI
- [src/backend/app/feeds.py](src/backend/app/feeds.py) — verified feed seed
- [src/frontend/app](src/frontend/app) — queue, article workspace, and settings
- [scripts/inshort](scripts/inshort) — repo-root CLI entrypoint
- [AGENTS.md](AGENTS.md) — vibe-coding rules
- [.agents/skills/inshort-pilot/SKILL.md](.agents/skills/inshort-pilot/SKILL.md) — how to run and extend this prototype

## API

The API allows `http://localhost:3000`. Refresh is a request, not a scheduler. Ollama and Notion credentials stay on the settings row.

**Auth (online pilot):** send `Authorization: Bearer <API_TOKEN>` on `/api/*`. `GET /health` has no auth.

**Agent ingest and triage**

- `GET /api/sources` — seeded feeds with `ingest_status`: `pending` | `fetching` | `ready` | `failed`
- `POST /api/ingest/refresh` — starts a non-blocking refresh; response includes the sources list; poll `GET /api/sources`
- `GET /api/articles?preference=useful|not_useful|none` — list includes `preference` (`useful` | `not_useful` | null) and `preference_at`
- `PATCH /api/articles/{id}` — optional `preference` (`useful` | `not_useful` | `null`) plus existing triage flags

**Reading loop (unchanged)**

- `POST /api/ingest/url` with `{"url": string}`
- `GET /api/articles` and `GET /api/articles/{id}`
- `PATCH /api/articles/{id}` with optional `opened`, `skipped`, `save_worthy`, `share_worthy`
- `POST /api/articles/{id}/summarize`
- `PUT /api/articles/{id}/notes` with `{"body": string}`
- `GET /api/articles/{id}/messages` and `POST /api/articles/{id}/messages` with `{"content": string}`
- `POST /api/articles/{id}/draft` and `PUT /api/articles/{id}/draft` with `{"body": string}`
- `POST /api/articles/{id}/notion`
- `GET /api/settings` and `PUT /api/settings`
- `GET /api/export`

Article list items include `id`, `title`, `source_name`, `published_at`, `capture_status`, `capture_note`, `priority`, the four triage flags, `preference`, `preference_at`, and `summary` (latest summary text, or null). Detail adds `canonical_url`, `author`, `extracted_text`, `notes`, `messages`, `draft`, and `notion_save`. Manual URLs have null `source_name` and `priority`. `POST /api/ingest/url` returns that detail plus `created`.

`GET /api/settings` returns the stored Ollama and Notion values so the local form can round-trip them. `PUT` updates only the fields it sends.

A Notion save that fails is HTTP 502 with `status` `failed`, `error_message`, and `notion_url` null. That row is stored. It is not a success. Ollama failures are HTTP 502 with `{"detail": "..."}` and do not store a summary or draft. Chat stores the user message even when the reply fails; the response is `{"messages": [...], "error": "..."}` and `error` is null when a reply was stored.

```bash
cd src/backend
source .venv/bin/activate
pytest
```

Pytest does not call Ollama or Notion. `GET /health` still needs Postgres. Pull requests and pushes to `main` run the same suite in [.github/workflows/ci.yml](.github/workflows/ci.yml).