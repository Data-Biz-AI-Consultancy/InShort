# AGENTS.md

Vibe-coding rules for the InShort personal pilot. Keep this file and [the pilot skill](.agents/skills/inshort-pilot/SKILL.md) aligned with the code.

## Scope

This prototype is one local user and one Postgres database. Prove the reading loop later: find an article, add personal thinking, save it or prepare a shareable draft.

The **agent-first online MVP** is still one database per tenant: a single Hetzner **CAX11** (Ubuntu ARM64) runs api + Postgres, exposes bearer-token `/api/*` for Hermes agents and [src/backend/app/cli.py](src/backend/app/cli.py), and keeps the Next.js UI optional. That is not multi-user auth or a multi-tenant product API.

Do not add Free/Paid plans, credits, admin usage, MCP, direct LinkedIn or Substack publishing, Hacker News, email digests, semantic search, or multi-user auth.

## One database, one user

The database is the tenant. A later user is another database, not a `user_id` column. Do not add an accounts table, row-level security, or tenant columns.

Postgres is the official `postgres` image in [docker-compose.yml](docker-compose.yml). Embeddings and `pgvector` are off. A later retrieval feature can migrate this same database to the `pgvector` image and add vector columns.

## Secrets

`.env` is local only and must not be committed. [.env.example](.env.example) contains `DATABASE_URL` only. The compose password is a local development password that matches that example. Ollama and Notion credentials are entered in Settings and stored in the `settings` row. The online pilot’s `API_TOKEN` is server env only (or `INSHORT_API_TOKEN` / `API_TOKEN` for the CLI). Never hardcode API keys, tokens, or production credentials in code or docs.

## Code

- Backend modules stay under about 400 lines. Split new behavior into focused modules instead of growing [src/backend/app/main.py](src/backend/app/main.py).
- Pin exact dependency versions in [src/backend/requirements.txt](src/backend/requirements.txt) and [src/backend/pyproject.toml](src/backend/pyproject.toml).
- Every text file ends with exactly one newline.
- When behavior or schema changes, update [README.md](README.md) and [SKILL.md](.agents/skills/inshort-pilot/SKILL.md) in the same change.
- Use relative links in markdown.

## Commits

If you commit, use [Conventional Commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`. Pull requests run backend pytest via [.github/workflows/ci.yml](.github/workflows/ci.yml). This repo does not run semantic-release yet.
