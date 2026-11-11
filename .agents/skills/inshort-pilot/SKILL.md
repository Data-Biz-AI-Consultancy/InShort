---
name: inshort-pilot
description: >-
  Run and extend the InShort personal newsletter workbench. Use when starting
  local Postgres, the FastAPI app, or the Next.js shells, or when adding RSS
  ingest, the reading queue, Ollama summaries, Notion saves, LinkedIn drafts,
  or JSON export on top of the existing schema.
---

# InShort personal pilot

Foundation for a single-user local newsletter workbench. One Postgres database is the one local user. FastAPI listens on port `8010`. Next.js App Router serves empty shells.

Out of this prototype: credits, MCP, accounts, `user_id`, row-level security, embeddings, and `pgvector`. A later tenant is another database. Vector search, if it is ever added, migrates this same database to the `pgvector` image.

## What is already here

- [docker-compose.yml](../../../docker-compose.yml) runs official `postgres:18.6` only.
- [src/backend/app/models.py](../../../src/backend/app/models.py) defines the tables. [src/backend/app/db.py](../../../src/backend/app/db.py) opens a synchronous SQLAlchemy session and `create_all` on startup, then inserts `settings` id `1` when that row is missing.
- [src/backend/app/main.py](../../../src/backend/app/main.py) exposes `GET /health` and allows the Next.js dev origin. It does not ingest, summarize, chat, draft, save to Notion, or export.
- [src/frontend/app](../../../src/frontend/app) has empty pages: `/` (queue), `/articles/[id]` (workspace), `/settings`. CSS variables are `--background` `#0A0B0E`, `--surface` `#161821`, `--gold` `#D4AF37`, `--cyan` `#00E5FF`, `--text` `#F0F3F6`, with Inter via `next/font`.
- [.env.example](../../../.env.example) has `DATABASE_URL` only. Ollama and Notion values live on the settings row, empty until the user enters them.

Do not scaffold this stack again. Fill the shells and add routes beside the existing app.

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

- API health: `http://localhost:8010/health` returns `{"status":"ok"}` after Postgres accepts connections. Startup creates the tables.
- Web: `http://localhost:3000`.

The app reads `DATABASE_URL` from the environment or the repo-root `.env`. It has no fallback URL and no API keys in code.

## Schema

| Table | Role |
| --- | --- |
| `sources` | `name`, `feed_url` (unique), `priority` (`high` or `normal`), `enabled`, `last_fetch_at`, `freshness_note` |
| `articles` | Optional `source_id` (manual URLs stay null), unique `canonical_url`, `title`, `author`, `published_at`, `extracted_text`, `capture_status` (`full`, `partial`, `failed`), `capture_note`. Independent flags: `opened`, `skipped`, `save_worthy`, `share_worthy` |
| `summaries`, `notes`, `messages`, `drafts` | `article_id`, `body`, `origin` (`source`, `ai`, `user`) |
| `notion_saves` | `article_id`, `body`, `origin`, `status` (`success` or `failed`), `notion_url`, `error_message` |
| `settings` | Singleton `id = 1`. `ollama_base_url` default `https://ollama.com/v1`, `ollama_api_key`, `ollama_model` default `gemma4:31b`, `include_instructions`, `skip_instructions`, `notion_token`, `notion_database_id` |

Use [src/backend/app/db.py](../../../src/backend/app/db.py) `get_session` for new routes. Keep each backend module under about 400 lines. Likely later modules: `ingest`, `extract`, `summarize`, `notion`, `export`, and route modules. Add `httpx`, `feedparser`, and `trafilatura` only when those modules land, pinned to exact versions in both [requirements.txt](../../../src/backend/requirements.txt) and [pyproject.toml](../../../src/backend/pyproject.toml).

## Leave for later work

- RSS refresh, manual URL extract, capture-status rules, and a verified feed seed.
- Real queue, article workspace, and settings behavior. The pages are shells.
- Ollama `POST /v1/chat/completions` summaries, notes, chat, and the LinkedIn copy draft.
- Explicit Notion save with a visible success URL or stored failure.
- JSON export of sources, articles, summaries, notes, messages, drafts, and Notion outcomes.
- Pytest and the browser pass of the reading loop.

Triage flags stay independent. Do not collapse them into one status. Do not hide partial or failed captures. Summaries of partial text must say the source text was incomplete once summarization exists.

When the schema or run steps change, update this skill and [README.md](../../../README.md) together. Text files end with exactly one newline. Commits, when requested, use Conventional Commits. There is no semantic-release pipeline in this repo yet.
