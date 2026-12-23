# Contributing

Thanks for helping with InShort.

## Setup

```bash
cp .env.example .env
docker compose up -d --build
cd src/backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest
cd ../../src/frontend
npm ci
npm test
```

`.env` is local-only. Never commit it, and never put real secrets in issues, pull requests, or logs.

## Pull requests

1. Keep changes focused.
2. Add or update tests when behavior changes.
3. Update [`README.md`](README.md), [`AGENTS.md`](AGENTS.md), and [`.agents/skills/inshort-pilot/SKILL.md`](.agents/skills/inshort-pilot/SKILL.md) in the same change.
4. Use relative paths in project markdown files.

## Architecture

InShort is an agent-first newsletter ingest API: Postgres, FastAPI, and an optional Next.js UI. This product repo publishes GHCR images (`inshort`, `inshort-web`) and does not deploy. Callers authenticate with Bearer tokens on `/api/*`. See [`AGENTS.md`](AGENTS.md).
