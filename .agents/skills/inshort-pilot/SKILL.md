---
name: inshort-pilot
description: >-
  Run and extend the InShort personal newsletter workbench. Use when starting
  local Postgres, the FastAPI app, or the Next.js shells, when operating the
  agent-first HTTP CLI against a deployed API, or when adding RSS ingest, the
  reading queue, Ollama summaries, Notion saves, LinkedIn drafts, or JSON
  export on top of the existing schema.
---

# InShort personal pilot

Foundation for a single-user newsletter workbench. One Postgres database is the one local user. FastAPI listens on port `8010`. Next.js App Router serves optional local shells.

**Agent-first online MVP:** primary clients are Hermes agents and [src/backend/app/cli.py](../../../src/backend/app/cli.py) (or [scripts/inshort](../../../scripts/inshort)). Deploy on Hetzner **CAX11** (Ubuntu **ARM64**) with `docker compose up` for **api** + **postgres**. Authenticate `/api/*` with `Authorization: Bearer <API_TOKEN>`. `GET /health` stays open.

Out of this prototype: credits, MCP, accounts, `user_id`, row-level security, embeddings, and `pgvector`. A later tenant is another database. Vector search, if it is ever added, migrates this same database to the `pgvector` image.

## What is already here

- [docker-compose.yml](../../../docker-compose.yml) runs official `postgres:18.6` only.
- [src/backend/app/models.py](../../../src/backend/app/models.py) defines the tables. [src/backend/app/db.py](../../../src/backend/app/db.py) opens a synchronous SQLAlchemy session and `create_all` on startup, then inserts `settings` id `1` when that row is missing.
- [src/backend/app/main.py](../../../src/backend/app/main.py) exposes `GET /health`, CORS for `http://localhost:3000`, and the reading API. Refresh is a button or agent request, not a scheduler.
- [src/backend/app/feeds.py](../../../src/backend/app/feeds.py) is the verified seed. Each feed returned items on 2026-11-11. Datapreneur is `high`. The others are `normal`: Hipster Data Stack, Andrew Chen, Thriving in Engineering, The Engineering Manager, Code Like a Girl (Substack, not the Medium feed), Data Berlin, Engineering Leadership, and Towards Data Science (`https://towardsdatascience.com/feed`). Data Berlin is a roundup: the newsletter text is stored and links inside it are not fetched. LinkedIn and the Ray Dalio Substack are not seeded. A source whose newest item is more than 90 days old gets `freshness_note`.
- [src/frontend/app](../../../src/frontend/app) is the queue, article workspace, and settings. CSS variables are `--background` `#0A0B0E`, `--surface` `#161821`, `--gold` `#D4AF37`, `--cyan` `#00E5FF`, `--text` `#F0F3F6`, with Inter via `next/font`. The queue reads `source_name` and `priority` from each article.
- [.env.example](../../../.env.example) has `DATABASE_URL` only. Ollama and Notion values live on the settings row, empty until the user enters them.

Do not scaffold this stack again. Postgres 18 mounts `/var/lib/postgresql`, not `/var/lib/postgresql/data`.

## Run locally

Requires Python 3.11 or newer (`sqlalchemy==2.1.8`). The system `python3` on some machines is 3.9; use 3.12.

```bash
cp .env.example .env
docker compose up -d

cd src/backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8010

cd src/frontend
npm install
npm run dev
```

- API health: `http://localhost:8010/health` returns `{"status":"ok"}` after Postgres accepts connections. Startup creates the tables via `create_all` (no alter of existing tables). Recreate the Postgres volume (or `ALTER` manually) if the DB predates `ingest_status` / `preference`.
- Web: `http://localhost:3000`.

The app reads `DATABASE_URL`, optional `API_TOKEN`, and `ALLOWED_ORIGINS` from the environment or the repo-root `.env`. It has no fallback database URL and no API keys in code.

### HTTP CLI

From `src/backend` with the venv active:

```bash
export INSHORT_BASE_URL=http://localhost:8010   # default
export API_TOKEN=...                            # or INSHORT_API_TOKEN; required for /api/* in the online pilot

python -m app.cli health
python -m app.cli refresh
python -m app.cli sources
python -m app.cli articles --preference useful
python -m app.cli article 1
python -m app.cli prefer 1 useful
```

JSON on stdout; non-zero exit on errors. `refresh` is non-blocking — poll `sources` until each `ingest_status` is `ready` or `failed`.

## Schema

| Table | Role |
| --- | --- |
| `sources` | `name`, `feed_url` (unique), `priority` (`high` or `normal`), `enabled`, `last_fetch_at`, `freshness_note`, `ingest_status` (`pending`, `fetching`, `ready`, `failed`) |
| `articles` | Optional `source_id` (manual URLs stay null), unique `canonical_url`, `title`, `author`, `published_at`, `extracted_text`, `capture_status` (`full`, `partial`, `failed`), `capture_note`. Independent flags: `opened`, `skipped`, `save_worthy`, `share_worthy`. Agent triage: `preference` (`useful` or `not_useful`, or null) and `preference_at` |
| `summaries`, `notes`, `messages`, `drafts` | `article_id`, `body`, `origin` (`source`, `ai`, `user`) |
| `notion_saves` | `article_id`, `body`, `origin`, `status` (`success` or `failed`), `notion_url`, `error_message` |
| `settings` | Singleton `id = 1`. `ollama_base_url` default `https://ollama.com/v1`, `ollama_api_key`, `ollama_model` default `gemma4:31b`, `include_instructions`, `skip_instructions`, `notion_token`, `notion_database_id` |

Use [src/backend/app/db.py](../../../src/backend/app/db.py) `get_session` for routes. Modules stay under about 400 lines: `ingest`, `extract`, `feed_parse`, `prompts`, `ollama`, `notion_client`, `notion_outcome`, `reading`, `export_data`, `cli`, and `app/routes`. `httpx==0.28.1`, `feedparser==6.0.14`, and `trafilatura==2.3.1` are pinned in [requirements.txt](../../../src/backend/requirements.txt) and [pyproject.toml](../../../src/backend/pyproject.toml). `pytest==9.2.0` covers capture status, the summary prompt, export origins, and Notion failure. It does not call Ollama or Notion.

## API

**Auth:** `Authorization: Bearer <API_TOKEN>` on `/api/*`. `GET /health` is open.

**Agent ingest and sources**

- `GET /api/sources` → sources with `ingest_status`
- `POST /api/ingest/refresh` → non-blocking; returns sources list; poll `GET /api/sources`
- `GET /api/articles?preference=useful|not_useful|none` → array with `preference` and `preference_at`
- `PATCH /api/articles/{id}` optional `preference` (`useful`, `not_useful`, or `null`) plus existing flags

**Reading loop (existing)**

- `POST /api/ingest/url` `{"url": string}` → article detail plus `created`
- `GET /api/articles` → array. Each item has `id`, `title`, `source_name`, `published_at`, `capture_status`, `capture_note`, `priority`, `opened`, `skipped`, `save_worthy`, `share_worthy`, `preference`, `preference_at`, and `summary` (text or null). High-priority sources sort first. Manual URLs use null `source_name` and `priority`.
- `GET /api/articles/{id}` → those fields plus `canonical_url`, `author`, `extracted_text`, `notes`, `messages`, `draft`, `notion_save`
- `PATCH /api/articles/{id}` optional `opened`, `skipped`, `save_worthy`, `share_worthy`. Flags stay independent. Returns detail.
- `POST /api/articles/{id}/summarize` → `{id, body, origin: "ai", created_at}`. Prompt includes include/skip instructions, keeps qualifications, does not invent facts, and labels the result as a summary. Partial or failed capture tells the model the source text was incomplete.
- `PUT /api/articles/{id}/notes` `{"body": string}` replaces the user note.
- `GET /api/articles/{id}/messages` → array of `{id, body, origin, created_at}`
- `POST /api/articles/{id}/messages` `{"content": string}` → `{messages, error}`. The user message is stored. `error` is set when no assistant reply was stored.
- `POST /api/articles/{id}/draft` uses only the article text and user notes. `PUT /api/articles/{id}/draft` `{"body": string}` keeps the draft editable and marks that edit `origin: "user"`. No publish.
- `POST /api/articles/{id}/notion` writes the source link, summary, and personal notes. Success is HTTP 200 with `status: "success"` and `notion_url`. Failure is HTTP 502 with `status: "failed"`, `error_message`, and `notion_url: null`, and that failure is stored.
- `GET /api/settings` and `PUT /api/settings` read and update the singleton row, including the local API key and Notion token.
- `GET /api/export` → `sources`, `articles`, `summaries`, `notes`, `messages`, `drafts`, `notion_saves`. Text rows keep `origin` of `source`, `ai`, or `user`. Settings secrets are not in the export.

Missing articles are HTTP 404 `{"detail": "Article not found."}`. A missing Ollama key on summarize or draft is HTTP 400. An Ollama failure is HTTP 502 `{"detail": "..."}` and does not store a summary or draft.

```bash
cd src/backend
source .venv/bin/activate
pytest
```

Pull requests and pushes to `main` run the same suite in [.github/workflows/ci.yml](../../../.github/workflows/ci.yml) (Python 3.12, no live Postgres required for these unit tests).

## Checked locally

A browser pass on `http://localhost:3000` refreshed nine feeds (170 articles: 142 full, 28 partial), opened a Datapreneur article, saved a note and an editable draft, and showed `Notion token or database id is missing.` for a save with empty Notion settings. Summary generation without an Ollama key shows `Ollama API key is missing.` and does not store a summary. Clipboard copy failed inside the automated browser (`Could not copy the draft`); the draft itself was saved.

Triage flags stay independent. Do not collapse them into one status. Do not hide partial or failed captures. Summaries of partial text say the source text was incomplete.

When the schema or run steps change, update this skill and [README.md](../../../README.md) together. Text files end with exactly one newline. Commits, when requested, use Conventional Commits. There is no semantic-release pipeline in this repo yet.