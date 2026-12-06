# AGENTS.md

Vibe-coding rules for the InShort personal pilot. Keep this file and [the pilot skill](.agents/skills/inshort-pilot/SKILL.md) aligned with the code.

## Scope

Agent-first newsletter ingest: Hermes agents and [src/backend/app/cli.py](src/backend/app/cli.py) against Postgres + FastAPI. Database **`InShort`**, Postgres schema **`InShort`** (not `public`), tables **`sources` + `articles` only**.

The online MVP is one Hetzner **CAX11** (Ubuntu ARM64) running api + Postgres (+ Caddy) with bearer-token `/api/*` over **HTTPS**. That is not multi-user auth or a multi-tenant product API.

Do not add Free/Paid plans, credits, admin usage, MCP, direct LinkedIn or Substack publishing, Hacker News, email digests, semantic search, multi-user auth, Ollama/Notion tables, or the old reading-loop tables (`summaries`, `notes`, `messages`, `drafts`, `notion_saves`, `settings`) unless the product scope explicitly expands again.

## One database, one user

The database is the tenant. A later user is another database, not a `user_id` column. Do not add an accounts table, row-level security, or tenant columns.

Postgres is the official `postgres` image in [docker-compose.yml](docker-compose.yml) with `POSTGRES_DB=InShort`. Embeddings and `pgvector` are off. After renaming the database or dropping tables, recreate the volume (`docker compose down -v`); `create_all` does not migrate or drop leftovers.

## Secrets

`.env` is local only and must not be committed. [.env.example](.env.example) has `DATABASE_URL`, `API_TOKEN`, and `ALLOWED_ORIGINS`. The compose password is a local development password that matches that example. The online pilot’s `API_TOKEN` is server env only. Never hardcode API keys, tokens, or production credentials in code or docs. Deploy Actions secrets (`HETZNER_*`, including pinned `HETZNER_SSH_KNOWN_HOSTS`) stay in GitHub — never commit them.

## Code

- Backend modules stay under about 400 lines. Split new behavior into focused modules instead of growing [src/backend/app/main.py](src/backend/app/main.py).
- Pin exact dependency versions in [src/backend/requirements.txt](src/backend/requirements.txt) and [src/backend/pyproject.toml](src/backend/pyproject.toml).
- Every text file ends with exactly one newline.
- When behavior or schema changes, update [README.md](README.md) and [SKILL.md](.agents/skills/inshort-pilot/SKILL.md) in the same change.
- Use relative links in markdown.

## Commits

If you commit, use [Conventional Commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`. Pull requests run backend pytest via [.github/workflows/ci.yml](.github/workflows/ci.yml).

Releases use [semantic-release](https://semantic-release.gitbook.io/) from [.releaserc.json](.releaserc.json). They are **manual only**: GitHub Actions → [Release](.github/workflows/release.yml) → Run workflow on `main` (optional dry run). A successful non–dry-run release then rsyncs `main` to the Hetzner pilot and recreates `api` + `caddy` with `--profile tls` when `INSHORT_DOMAIN` is set on the host (skip with `skip_deploy`). Do not add push/tag automations that publish without an explicit click. Deploy secrets stay in GitHub Actions (`HETZNER_*`); never commit them.
