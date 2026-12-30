---
name: inshort-pilot
description: >-
  Run and extend the InShort agent-first newsletter ingest API. Use when
  starting local Postgres and the FastAPI app, operating the HTTP CLI, pulling
  GHCR images for self-host, or extending RSS ingest, sources, articles, or
  preference triage on the minimal schema.
---

# InShort

One Postgres database named **`InShort`** is the one local tenant. Tables live in schema **`InShort`** (not `public`): **`sources`**, **`articles`**, and **`api_keys`**. FastAPI listens on port `8010`.

**Product repo:** InShort publishes `ghcr.io/data-biz-ai-consultancy/inshort` and `ghcr.io/data-biz-ai-consultancy/inshort-web` and does not deploy. Self-host with [docker-compose.prod.yml](../../../docker-compose.prod.yml) — see [deploy/self-host.md](../../../deploy/self-host.md). Controllers pin `INSHORT_IMAGE_TAG` / `INSHORT_WEB_IMAGE_TAG` to `vX.Y.Z`. Authenticate `/api/*` with `Authorization: Bearer <token>` — env `API_TOKEN` and/or UI-minted keys (`REQUIRE_API_TOKEN=1` in prod). `GET /health` stays open. Public demo: `https://inshort.databizaitech.com`. Generic self-host URL: `https://inshort.example.com`.

Optional schema-aligned Next.js UI in [src/frontend](../../../src/frontend): overview (`/`), triage (`/triage`), articles, sources, stats/export, Integration (`/integration`). Browser calls same-origin `/bff`; the route forwards to the API with server-only `API_TOKEN` (never shown in the UI). Integration manages the Ollama vault (save/clear/test), mints/revokes agent keys, and links to Swagger. Optional OSS TLS (`--profile tls`) basic-auths `/` + `/bff` while agents keep Bearer on `/api/*`. Hosted / controller path: attach to `jager_network`; proxy `inshort-api:8010` and `inshort-web:3000`; do not publish 80/443 from InShort.

Out of this prototype: credits, MCP, accounts, `user_id`, row-level security, embeddings, `pgvector`, live Ollama/LLM scoring in ingest, Notion, persisted summary rows, notes, messages, drafts, and settings rows. A later tenant is another database. On-demand triage briefs use Ollama Cloud (`OLLAMA_*`, `app/ollama_client.py`, `app/triage_summary.py`); responses are ephemeral. `app/ai_score.py` stays dormant for ingest (Hermes writes `ai_score` via PATCH).

[Horizon](https://github.com/Thysrael/Horizon) is a reference for later InShort work. See [docs/horizon.md](../../../docs/horizon.md). Current schema and ingest rules stay until codice OD-17 closes. Horizon is inspiration, not the preferred InShort workflow.

## What is already here

- [docker-compose.yml](../../../docker-compose.yml) runs `postgres:18.6` with `POSTGRES_DB=InShort` plus `api` and `web`. Containers: `inshort-postgres`, `inshort-api`, `inshort-web` (prod TLS profile also adds `inshort-caddy`; keep local and prod compose files separate).
- [src/backend/app/models.py](../../../src/backend/app/models.py) defines `sources`, `articles`, and `api_keys` under schema `InShort`. [src/backend/app/db.py](../../../src/backend/app/db.py) creates that schema, then `create_all`, then idempotent preference enum sync + legacy row migration (`useful`→`signal`, `not_useful`→`noise`).
- [src/backend/app/main.py](../../../src/backend/app/main.py) exposes `GET /health` and the agent API. Refresh is a request, not a scheduler.
- [src/backend/app/url_safety.py](../../../src/backend/app/url_safety.py) blocks private/link-local/metadata fetch targets; [extract.py](../../../src/backend/app/extract.py) re-validates redirects and caps bodies.
- [src/backend/app/feeds.py](../../../src/backend/app/feeds.py) is the verified seed. Datapreneur is `high`; the others are `normal`. Data Berlin is a roundup (newsletter body only).
- [src/frontend](../../../src/frontend) — optional schema-aligned UI (overview / triage / articles / sources / stats-export / Integration) + `/bff`; La Passione tokens in [DESIGN.md](../../../src/frontend/DESIGN.md). Agent rules live in root [AGENTS.md](../../../AGENTS.md) only.
- [.env.example](../../../.env.example) has `DATABASE_URL` (database `InShort`), `API_TOKEN`, and `ALLOWED_ORIGINS`. Prod TLS **requires** `UI_BASIC_USER` / `UI_BASIC_PASSWORD_HASH` on the host before `--profile tls` (caddy `hash-password`; escape `$` as `$$` — see [.env.production.example](../../../.env.production.example)). Production compose pulls GHCR and does not build.

Do not scaffold this stack again. Postgres 18 mounts `/var/lib/postgresql`, not `/var/lib/postgresql/data`. Recreate the volume after renaming the database or nuking tables (`docker compose down -v`). Production Postgres stays unpublished.

## Run locally

Requires Python 3.11 or newer (`sqlalchemy==2.1.8`). Prefer 3.12.

```bash
cp .env.example .env
docker compose down -v
docker compose up -d --build

cd src/backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8010
```

- API health: `http://localhost:8010/health`
- Credentials: user `inshort`, password `inshort`, database `InShort`, schema `InShort`, port `5432`. `public` is dropped (init script + API startup).

### Clone prod → local DB

Prod Postgres is not published. With local `inshort-postgres` up: `export INSHORT_SSH_HOST=…` then [scripts/db-clone-from-prod](../../../scripts/db-clone-from-prod) (`-y` skips the overwrite prompt). Optional `INSHORT_SSH_USER` / `INSHORT_DEPLOY_PATH` / `INSHORT_SSH_IDENTITY`. Overwrites local schema `InShort` and syncs `article_preference` labels (`noise`, `signal`, `gold`) plus legacy row migration; do not commit dumps.

### Optional UI

Local compose already starts `inshort-web` on `http://localhost:3000` (`API_INTERNAL_URL=http://inshort-api:8010`). For host hot reload:

```bash
cd src/frontend
cp .env.example .env.local
npm install
npm run dev
```

Open `http://localhost:3000`. Set `API_TOKEN` in `.env.local` when the API requires Bearer (BFF only; never shown in UI). Never use `NEXT_PUBLIC_` for the token. Integration links to Swagger via `NEXT_PUBLIC_DOCS_URL` (local default `http://localhost:8010/docs`; same-origin reverse proxy `/docs`) and mints agent keys for Hermes/CLI.

### HTTP CLI

```bash
export INSHORT_BASE_URL=http://localhost:8010
export API_TOKEN=...

python -m app.cli health
python -m app.cli refresh
python -m app.cli refresh-source 1
python -m app.cli sources
python -m app.cli source-add "Example Feed" https://newsletter.example.com/feed --priority high
python -m app.cli source-patch 1 --name "Example Feed Daily" --priority high
python -m app.cli source-delete 1
python -m app.cli articles --preference signal --source-id 1 --q documentation
python -m app.cli triage --limit 20 --offset 0
python -m app.cli prefer-bulk 1 2 3 signal
python -m app.cli prefer 1 gold
python -m app.cli overview
python -m app.cli stats
python -m app.cli article 1
python -m app.cli prefer 1 signal
python -m app.cli export --min-preference gold --limit 5
python -m app.cli article-delete 1
```

Against a hosted or self-hosted URL: `export INSHORT_BASE_URL=https://inshort.example.com`.

## Schema

| Table | Role |
| --- | --- |
| `sources` | `name`, `feed_url` (unique), `priority` (`high` or `normal`), `enabled`, `ingest_status` (`pending`, `fetching`, `ready`, `failed`), `last_fetch_at`, `freshness_note` |
| `articles` | Optional `source_id`, unique `canonical_url`, `title`, `author`, `published_at`, `extracted_text`, `capture_status` (`full`, `partial`, `failed`), `capture_note`, triage flags (`opened`, `skipped`, `save_worthy`, `share_worthy`), `preference` (`noise` / `signal` / `gold` / null), `preference_at`, Hermes `ai_score` (0..1, nullable), `ai_scored_at` |
| `api_keys` | Optional `name` (label), `prefix` (first chars of plaintext), `key_hash` (SHA-256 hex), `created_at`, `revoked_at` (nullable soft-revoke). Full token returned only on create or rotate. |

Modules stay under about 400 lines: `ingest`, `extract`, `url_safety`, `feed_parse`, `reading`, `overview`, `source_kind`, `stats`, `export_data`, `cli`, `auth`, and `app/routes`. Pin exact versions in [requirements.txt](../../../src/backend/requirements.txt) and [pyproject.toml](../../../src/backend/pyproject.toml).

## API

**Auth:** `Authorization: Bearer <token>` on `/api/*` — env `API_TOKEN` and/or non-revoked minted keys. `GET /health` is open. Self-host OpenAPI: `https://inshort.example.com/docs` when `EXPOSE_DOCS=1`.

- `GET /api/api-keys` → `{id, name, prefix, created_at, revoked_at}[]` (never plaintext)
- `POST /api/api-keys` `{name?}` → same fields + `token` (full, once); deletes any prior active key (single active)
- `POST /api/api-keys/{id}/rotate` → same fields + `token` (full, once); keeps `id`/`name`; old secret stops matching
- `POST /api/api-keys/{id}/revoke` → soft-revoke → 204
- `DELETE /api/api-keys/{id}` → hard delete row → 204
- Auth: Bearer required when env `API_TOKEN` is set or an active minted key exists (match env or minted hash)
- `GET /api/sources` → sources with `ingest_status`
- `POST /api/sources` `{name, feed_url, priority?, enabled?}` → 201 (409 on duplicate `feed_url`)
- `PATCH /api/sources/{id}` → optional `name`, `priority`, `enabled` (not `feed_url`)
- `DELETE /api/sources/{id}` → 204 (article `source_id` set null)
- `POST /api/ingest/refresh` → non-blocking; poll `GET /api/sources`. Enabled sources refresh in priority → source quality → staleness order. Verified seeds insert only when sources is empty so deletes stick.
- `POST /api/ingest/refresh/{id}` → selective refresh → 202; missing → 404; disabled → 400
- `POST /api/ingest/url` `{"url": string}` → article detail plus `created`
- `GET /api/articles?preference=signal|gold|noise|none&source_id=&q=` — filters AND together; sorted by priority → `coalesce(ai_score, source_quality)` → `published_at` → `id`
- `GET /api/articles/triage?source_id=&q=&limit=20&offset=0` → unrated articles with full text (limit max 100)
- `POST /api/articles/triage/summary` → optional `{limit?, source_id?, q?, ollama_api_key?}`; Ollama Cloud executive brief (default limit 20, max 50; body key or env `OLLAMA_API_KEY`). Integration stores a tab-scoped encrypted key (`src/frontend/lib/ollama-key-vault.ts`, `sessionStorage` keys `inshort.ollama_wrap.v1` / `inshort.ollama_api_key.v1`); Triage loads it and passes `ollama_api_key` via `/bff` only for this POST
- `POST /api/ollama/test` → optional `{ollama_api_key?}`; cheap Ollama Cloud key probe (`GET /v1/models`). Body key or env `OLLAMA_API_KEY`; returns `{ok, message}`; never stores or echoes the key (503 if neither set; 502 on reject/upstream failure). Integration **Test** uses draft key if filled, else vault key, else server fallback
- `GET /api/articles/{id}` → list fields plus `canonical_url`, `author`, `extracted_text`, `source_quality`, `rank_score`
- `PATCH /api/articles/bulk` `{ids, preference}` (`noise` \| `signal` \| `gold`) → `{"updated": N}` (cap 500)
- `PATCH /api/articles/{id}` → optional triage flags, `preference`, and Hermes `ai_score` (0..1 or null)
- `DELETE /api/articles/{id}` → 204
- `GET /api/overview` → sources, `source_kinds` (Substack / WordPress / YouTube / Medium from `feed_url`), `to_review` (unrated within 14d), `stale_count`/`stale_pct` (unrated older than 14d; computed, not a preference enum), `processed_count`/`processed_pct` (preference set), `read_count`/`read_pct` (`opened`), global preference KPIs
- `GET /api/stats` → global counts/`gold_pct`; per-source `gold_count`, gold-aware `quality` (`signal_ratio` alias)
- `GET /api/export?min_preference=&source_id=&limit=` → `{sources, articles}`; default excludes `noise`; tier filter `noise` < `signal` < `gold`

**Triage cycle (two calls):** `GET /api/articles/triage` → `PATCH /api/articles/bulk`.

Missing articles are HTTP 404 `{"detail": "Article not found."}`.

```bash
cd src/backend
source .venv/bin/activate
pytest
```

```bash
cd src/frontend
npm test
```

Pull requests and pushes to `main` run gitleaks, backend pytest, frontend Vitest, and Compose validate in [.github/workflows/ci.yml](../../../.github/workflows/ci.yml). After tests pass on `main`, CI publishes GHCR `:staging` and `:sha-<short>` for both images.

**Releases** are manual only: Actions → [Release](../../../.github/workflows/release.yml) → Run workflow on `main` (optional dry run). [semantic-release](../../../.releaserc.json) versions from Conventional Commits; a real release publishes `:vX.Y.Z`, `:X.Y.Z`, `:production`, and `:latest` for both images. InShort does not SSH, rsync, rebuild a host, or dispatch a controller deploy. Do not auto-publish production tags on push.

When the schema, tooling, or run steps change, update this skill, [README.md](../../../README.md), and root [AGENTS.md](../../../AGENTS.md) together. Text files end with exactly one newline.
