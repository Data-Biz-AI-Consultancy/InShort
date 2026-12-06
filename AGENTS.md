# AGENTS.md

Vibe-coding rules for the InShort personal pilot. Keep this file and [the pilot skill](.agents/skills/inshort-pilot/SKILL.md) aligned with the code. This root file is the **single agent source of truth** — do not maintain a separate `src/frontend/AGENTS.md`.

## Scope

Agent-first newsletter ingest: Hermes agents and [src/backend/app/cli.py](src/backend/app/cli.py) against Postgres + FastAPI. Database **`InShort`**, Postgres schema **`InShort`** (not `public`), tables **`sources` + `articles` + `api_keys`**.

The online MVP is one Hetzner **CAX11** (Ubuntu ARM64) running api + Postgres (+ Caddy, optional Next `web`) with bearer-token `/api/*` over **HTTPS**. That is not multi-user auth or a multi-tenant product API. Env **`API_TOKEN`** remains the BFF/CLI bootstrap Bearer and stays valid; UI-minted agent keys (hashed in `api_keys`) are additional accepted tokens — **at most one active minted key** (create deletes prior active; rotate replaces the secret in place; revoke soft-disables; delete removes the row). Auth is required when env `API_TOKEN` is set **or** any active minted key exists (so rotated/revoked secrets stop working even if env token was left blank). The Integration page never reveals env `API_TOKEN`.

Do not add Free/Paid plans, credits, admin usage, MCP, direct LinkedIn or Substack publishing, Hacker News, email digests, semantic search, multi-user auth, Ollama/Notion tables, or the old reading-loop tables (`summaries`, `notes`, `messages`, `drafts`, `notion_saves`, `settings`) unless the product scope explicitly expands again. Hermes queue rank uses `articles.ai_score` (PATCH) plus preference-derived `source_quality` on list/triage; ingest does not call LLMs. On-demand triage executive summaries use Ollama Cloud via `OLLAMA_*` and `app/triage_summary.py` (ephemeral API response only). The API accepts optional per-request `ollama_api_key` on that route and on `POST /api/ollama/test` (key probe); never persist or echo it. `app/ai_score.py` remains dormant for ingest scoring.

## Optional schema-aligned UI

[src/frontend](src/frontend) is an optional Next.js UI aligned to the same sources/articles/`api_keys` schema:

- Pages: overview (`/`), triage (`/triage`), articles list + detail, sources, stats/export, **Integration** (`/integration`)
- Browser calls same-origin `/bff` only; [app/bff/[...path]/route.ts](src/frontend/app/bff/[...path]/route.ts) forwards to the API and injects server-only `API_TOKEN` (never `NEXT_PUBLIC_` for the token; never shown in the UI)
- Design tokens: La Passione in [src/frontend/DESIGN.md](src/frontend/DESIGN.md) (void / gold / obsidian)
- Local compose: [docker-compose.yml](docker-compose.yml) runs containers `postgres`, `api`, and `web` (`web` builds from `src/frontend`, publishes `3000`, `API_INTERNAL_URL=http://api:8010`, `NEXT_PUBLIC_DOCS_URL=http://localhost:8010/docs`)
- Host DX alternative: `cd src/frontend && npm run dev` with [src/frontend/.env.example](src/frontend/.env.example) → `.env.local`
- **Integration** (`/integration`): Ollama Cloud key save/clear/test via [`lib/ollama-key-vault.ts`](src/frontend/lib/ollama-key-vault.ts) (AES-GCM + PBKDF2 in `sessionStorage`: `inshort.ollama_wrap.v1`, `inshort.ollama_api_key.v1`; tab-scoped). **Test** posts draft (or vault) key to `POST /api/ollama/test` via `/bff` — cheap `GET /v1/models` probe; never persists or echoes the key. Mint/list/rotate/revoke/delete agent API keys (`GET`/`POST`/`POST …/rotate`/`POST …/revoke`/`DELETE` `/api/api-keys` via `/bff` — full token shown once in React state on create or rotate); Swagger link (`NEXT_PUBLIC_DOCS_URL`, default `/docs`; local compose/dev uses `http://localhost:8010/docs`). Not a strong secret boundary under XSS.
- Triage **Executive summary** still loads the vault key (or server `OLLAMA_API_KEY` fallback) and sends plaintext only in the `POST /api/articles/triage/summary` JSON body as `ollama_api_key` via `/bff` — Ollama key chrome lives on Integration, not Triage.
- Pilot TLS profile ([docker-compose.prod.yml](docker-compose.prod.yml) `--profile tls`): `web` + Caddy; host `.env` **must** set `UI_BASIC_USER` / `UI_BASIC_PASSWORD_HASH` (caddy `hash-password`; escape `$` as `$$`) before TLS up or Release deploy — Caddy basic-auths `/` + `/bff` while agents keep Bearer on `/api/*` (see [.env.production.example](.env.production.example))

### Next.js agent rules

This Next.js 16 app can differ from older Next training data — read guides under `src/frontend/node_modules/next/dist/docs/` before changing frontend code, and heed deprecation notices. [src/frontend/next.config.ts](src/frontend/next.config.ts) sets `agentRules: false` so `next dev` does not regenerate `src/frontend/AGENTS.md`. That path is gitignored; if a stub reappears locally, delete it and keep guidance here.

## One database, one user

The database is the tenant. A later user is another database, not a `user_id` column. Do not add an accounts table, row-level security, or tenant columns.

Postgres is the official `postgres` image in [docker-compose.yml](docker-compose.yml) with `POSTGRES_DB=InShort`. Embeddings and `pgvector` are off. After renaming the database or dropping tables, recreate the volume (`docker compose down -v`); `create_all` does not migrate or drop leftovers. API `init_db` runs `ensure_preference_enum` (adds `noise`/`signal`/`gold` plus legacy labels on existing types) and `migrate_preference_labels` (`useful`→`signal`, `not_useful`→`noise` on article rows); unused legacy enum values may remain on the Postgres type until a volume recreate.

## Secrets

`.env` is local only and must not be committed. [.env.example](.env.example) has `DATABASE_URL`, `API_TOKEN`, and `ALLOWED_ORIGINS`. The compose password is a local development password that matches that example. The online pilot’s `API_TOKEN` is server env only. Pilot TLS also requires `UI_BASIC_USER` / `UI_BASIC_PASSWORD_HASH` on the host (documented in [.env.production.example](.env.production.example)); Release preflights them when `INSHORT_DOMAIN` is set. Never hardcode API keys, tokens, or production credentials in code or docs. Deploy Actions secrets (`HETZNER_*`, including pinned `HETZNER_SSH_KNOWN_HOSTS`) stay in GitHub — never commit them.

## Clone prod DB → local

Prod Postgres is not published; [scripts/db-clone-from-prod](scripts/db-clone-from-prod) SSHs to the pilot, runs `pg_dump` inside the remote `postgres` container (password from server `.env` / compose), then drops/recreates local schema `InShort` and restores. After restore it syncs `article_preference` enum labels (`noise`, `signal`, `gold`) and migrates legacy `useful`/`not_useful` rows so triage works without restarting into a fresh volume. **Overwrites local sources + articles.** Requires local `docker compose` postgres up. Never commit dumps (`*.dump` / `tmp/` are gitignored).

```bash
export HETZNER_HOST=your.pilot.ip   # or INSHORT_SSH_HOST
# optional: HETZNER_SSH_USER (default root), HETZNER_DEPLOY_PATH (default /opt/InShort), HETZNER_SSH_IDENTITY
./scripts/db-clone-from-prod          # prompts; use -y to skip
```

## Code

- Backend modules stay under about 400 lines. Split new behavior into focused modules instead of growing [src/backend/app/main.py](src/backend/app/main.py).
- Pin exact dependency versions in [src/backend/requirements.txt](src/backend/requirements.txt), [src/backend/pyproject.toml](src/backend/pyproject.toml), and [src/frontend/package.json](src/frontend/package.json).
- Every text file ends with exactly one newline.
- When behavior, schema, tooling, or run steps change, update [AGENTS.md](AGENTS.md), [README.md](README.md), and [SKILL.md](.agents/skills/inshort-pilot/SKILL.md) in the same change.
- Use relative links in markdown.

## Tests

Backend (no live Postgres required for unit tests):

```bash
cd src/backend
source .venv/bin/activate
pytest
```

Frontend (Vitest; mocks `fetch` / BFF — no live API or Postgres):

```bash
cd src/frontend
npm test
```

Pull requests and pushes to `main` run both suites in [.github/workflows/ci.yml](.github/workflows/ci.yml) (`backend-tests` → `pytest -q`, `frontend-tests` → `npm test`).

## Commits

If you commit, use [Conventional Commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`.

Releases use [semantic-release](https://semantic-release.gitbook.io/) from [.releaserc.json](.releaserc.json). They are **manual only**: GitHub Actions → [Release](.github/workflows/release.yml) → Run workflow on `main` (optional dry run). A successful non–dry-run release then rsyncs `main` to the Hetzner pilot and recreates `api` + `web` + `caddy` with `--profile tls` when `INSHORT_DOMAIN` is set on the host (requires `UI_BASIC_*` in host `.env`; skip with `skip_deploy`). Do not add push/tag automations that publish without an explicit click. Deploy secrets stay in GitHub Actions (`HETZNER_*`); never commit them.
