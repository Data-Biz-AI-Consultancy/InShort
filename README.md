# InShort

Local, single-user newsletter workbench. Postgres, a FastAPI reading API, and Next.js pages for the queue, article workspace, and settings.

One database is one local user. Ollama and Notion credentials are stored in Postgres from Settings. They are not in [.env.example](.env.example).

## Run locally

Python 3.11 or newer is required. Docker runs Postgres. The API listens on port `8010`. The web app listens on port `3000`.

```bash
cp .env.example .env
docker compose up -d
```

Postgres is the official `postgres:18.6` image from [docker-compose.yml](docker-compose.yml). `pgvector` is not enabled.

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
- [src/backend/app/feeds.py](src/backend/app/feeds.py) — verified feed seed
- [src/frontend/app](src/frontend/app) — queue, article workspace, and settings
- [AGENTS.md](AGENTS.md) — vibe-coding rules
- [.agents/skills/inshort-pilot/SKILL.md](.agents/skills/inshort-pilot/SKILL.md) — how to run and extend this prototype

## API

The API allows `http://localhost:3000`. Refresh is a request, not a scheduler. Ollama and Notion credentials stay on the settings row.

- `POST /api/ingest/refresh` seeds verified feeds and fetches them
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

Article list items include `id`, `title`, `source_name`, `published_at`, `capture_status`, `capture_note`, `priority`, the four triage flags, and `summary` (latest summary text, or null). Detail adds `canonical_url`, `author`, `extracted_text`, `notes`, `messages`, `draft`, and `notion_save`. Manual URLs have null `source_name` and `priority`. `POST /api/ingest/url` returns that detail plus `created`.

`GET /api/settings` returns the stored Ollama and Notion values so the local form can round-trip them. `PUT` updates only the fields it sends.

A Notion save that fails is HTTP 502 with `status` `failed`, `error_message`, and `notion_url` null. That row is stored. It is not a success. Ollama failures are HTTP 502 with `{"detail": "..."}` and do not store a summary or draft. Chat stores the user message even when the reply fails; the response is `{"messages": [...], "error": "..."}` and `error` is null when a reply was stored.

```bash
cd src/backend
source .venv/bin/activate
pytest
```

Pytest does not call Ollama or Notion. `GET /health` still needs Postgres.
