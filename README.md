# InShort

Local, single-user newsletter workbench. This checkout is the foundation: Postgres, a FastAPI app that creates the schema, and empty Next.js pages for the queue, article workspace, and settings.

One database is one local user. Ollama and Notion credentials are stored in Postgres from Settings later. They are not in [.env.example](.env.example).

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

Open `http://localhost:3000` for the queue shell, `http://localhost:3000/settings` for settings, and `http://localhost:3000/articles/1` for the article shell.

## Layout

- [src/backend/app/models.py](src/backend/app/models.py) — `sources`, `articles`, `summaries`, `notes`, `messages`, `drafts`, `notion_saves`, `settings`
- [src/backend/app/main.py](src/backend/app/main.py) — health check only
- [src/frontend/app](src/frontend/app) — empty App Router pages and the color tokens
- [AGENTS.md](AGENTS.md) — vibe-coding rules
- [.agents/skills/inshort-pilot/SKILL.md](.agents/skills/inshort-pilot/SKILL.md) — how to run and extend this prototype

RSS ingest, article actions, Ollama, Notion, LinkedIn drafts, JSON export, and end-to-end tests are not implemented yet.
