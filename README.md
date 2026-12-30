# InShort

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

Agent-first newsletter ingest API. One Postgres database is one tenant. Hermes agents and the thin HTTP CLI are the primary clients. The optional Next.js UI under [src/frontend](src/frontend) matches the sources/articles/`api_keys` schema (overview, triage, sources, article detail, stats, export, Integration) and talks through a same-origin `/bff` proxy.

InShort is a product repo: it publishes images and does not deploy itself.

[Horizon](https://github.com/Thysrael/Horizon) is a reference for later InShort work. The 2026-12-30 local evaluation is in [docs/horizon.md](docs/horizon.md). Current schema, API, and images stay; Horizon is inspiration, not the preferred InShort workflow.

## Images and runtime

| Piece | Role |
| --- | --- |
| API image | `ghcr.io/data-biz-ai-consultancy/inshort` from the root [`Dockerfile`](Dockerfile) |
| UI image | `ghcr.io/data-biz-ai-consultancy/inshort-web` from [`src/frontend/Dockerfile`](src/frontend/Dockerfile) |
| Database | Postgres database **`InShort`**, schema **`InShort`** (not `public`); tables: `sources`, `articles`, `api_keys` |
| Bearer token | `Authorization: Bearer <token>` on every `/api/*` route — env `API_TOKEN` and/or UI-minted keys; `GET /health` stays open (no error details) |
| Optional UI | Reverse-proxy basic-auth on `/` and `/bff`; BFF injects server-only `API_TOKEN` (never `NEXT_PUBLIC_`, never shown in UI); Integration mints agent keys + Ollama vault (save/clear/test) |
| [src/backend/app/cli.py](src/backend/app/cli.py) | JSON CLI over HTTP — [scripts/inshort](scripts/inshort) from repo root |

Public demo: `https://inshort.databizaitech.com`. Self-host and image pull: [deploy/self-host.md](deploy/self-host.md) and [docker-compose.prod.yml](docker-compose.prod.yml) (`REQUIRE_API_TOKEN=1`). Controllers pin `INSHORT_IMAGE_TAG` / `INSHORT_WEB_IMAGE_TAG` to `vX.Y.Z`.

Deploy secrets (`DATABASE_URL`, `API_TOKEN`, etc.) live in the host or controller environment. They are not committed.

Outbound RSS/page fetches allow only public `http`/`https` targets (no private, link-local, or metadata addresses), re-check redirects, and cap response bodies.

### CLI

```bash
export INSHORT_BASE_URL=http://localhost:8010
export API_TOKEN=your-token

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
python -m app.cli prefer 42 gold
python -m app.cli overview
python -m app.cli stats
python -m app.cli article 42
python -m app.cli prefer 42 signal
python -m app.cli export --min-preference gold --limit 5
python -m app.cli article-delete 42
```

After `refresh`, poll `sources` until `ingest_status` is `ready` or `failed`. Against a hosted or self-hosted URL, set `INSHORT_BASE_URL=https://inshort.example.com`.

## Run locally

Python 3.11 or newer. Recreate the Postgres volume when switching to database `InShort` or after schema nukes (`create_all` does not drop old tables).

```bash
cp .env.example .env
docker compose down -v
docker compose up -d --build
```

```bash
cd src/backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8010
```

`GET http://localhost:8010/health` returns `{"status":"ok"}` when Postgres accepts connections. Startup creates schema `InShort` with `sources`, `articles`, and `api_keys`. Local `/docs` is on unless `REQUIRE_API_TOKEN=1` or `EXPOSE_DOCS=0`.

Local credentials: user `inshort`, password `inshort`, database `InShort`, schema `InShort`, port `5432`. The default `public` schema is dropped on API startup and on fresh Postgres volumes ([docker/postgres/init/00-inshort-schema.sql](docker/postgres/init/00-inshort-schema.sql)). Local containers are `inshort-postgres`, `inshort-api`, and `inshort-web`.

### Clone production data into local Postgres

Prod Postgres is not on a public port. [scripts/db-clone-from-prod](scripts/db-clone-from-prod) SSHs to a self-hosted stack, dumps schema `InShort` via `docker compose exec` on the host, then restores into local compose (overwrites local data) and syncs `article_preference` labels (`noise`, `signal`, `gold`) plus legacy row migration. Set `INSHORT_SSH_HOST`; optional user/path/identity are documented in [deploy/self-host.md](deploy/self-host.md).

```bash
docker compose up -d postgres
export INSHORT_SSH_HOST=your.host.example
./scripts/db-clone-from-prod   # or -y to skip the overwrite prompt
```

### Optional UI (local)

[docker-compose.yml](docker-compose.yml) already builds `web` from [src/frontend](src/frontend) on port `3000` (`API_INTERNAL_URL=http://inshort-api:8010`, `API_TOKEN` from `.env`). After `docker compose up -d --build`, open `http://localhost:3000`.

For host-side hot reload instead of the compose image:

```bash
cd src/frontend
cp .env.example .env.local   # API_INTERNAL_URL=http://localhost:8010; API_TOKEN if the API requires it
npm install
npm run dev                  # http://localhost:3000 — browser calls /bff only
```

Design tokens live in [src/frontend/DESIGN.md](src/frontend/DESIGN.md) (La Passione: void / gold / obsidian). **Integration** (`/integration`) manages the Ollama Cloud key vault (save/clear/**Test** via `POST /api/ollama/test`), mints/revokes agent API keys, and links to Swagger (`NEXT_PUBLIC_DOCS_URL`). The optional OSS TLS profile **requires** `UI_BASIC_USER` / `UI_BASIC_PASSWORD_HASH` (Caddy basic-auths UI/`/bff`; generate with `caddy hash-password`, escape `$` as `$$` — see [.env.production.example](.env.production.example)).

## Layout

- [src/backend/app/models.py](src/backend/app/models.py) — schema `InShort`: `sources`, `articles`, `api_keys`
- [src/backend/app/main.py](src/backend/app/main.py) — health + agent API
- [src/backend/app/url_safety.py](src/backend/app/url_safety.py) — SSRF checks for outbound fetches
- [src/backend/app/cli.py](src/backend/app/cli.py) — HTTP CLI
- [src/backend/app/feeds.py](src/backend/app/feeds.py) — verified feed seed
- [src/frontend](src/frontend) — optional Next.js UI (incl. Integration) + `/bff` proxy
- [docker-compose.yml](docker-compose.yml) — local containers `inshort-postgres` + `inshort-api` + `inshort-web`
- [docker-compose.prod.yml](docker-compose.prod.yml) — GHCR pull: API + UI + Postgres on `jager_network` (+ `inshort-caddy` with `--profile tls`)
- [AGENTS.md](AGENTS.md) — vibe-coding rules (single agent source of truth)
- [.agents/skills/inshort-pilot/SKILL.md](.agents/skills/inshort-pilot/SKILL.md) — run and extend
- [docs/horizon.md](docs/horizon.md) — Horizon reference evaluation

## API

**Auth:** `Authorization: Bearer <token>` on `/api/*` when auth is required — env `API_TOKEN` (BFF/CLI bootstrap) and non-revoked UI-minted keys (hashed in `api_keys`). `GET /health` is open.

- `GET /api/api-keys` — list keys: `id`, `name`, `prefix`, `created_at`, `revoked_at` (never plaintext)
- `POST /api/api-keys` — optional `{name?}` → create (deletes any prior active key — single active); full `token` **once**
- `POST /api/api-keys/{id}/rotate` — reissue secret for an active key (same `id`/`name`); previous token stops matching; full `token` **once**
- `POST /api/api-keys/{id}/revoke` — soft-revoke (`revoked_at`); revoked hashes stop matching
- `DELETE /api/api-keys/{id}` — permanently delete the row (active or revoked)
- Auth on `/api/*` when env `API_TOKEN` is set or an active minted key exists (Bearer must match env token or that key)
- `GET /api/sources` — `ingest_status`: `pending` | `fetching` | `ready` | `failed`
- `POST /api/sources` — add a feed `{name, feed_url, priority?, enabled?}` → 201; duplicate `feed_url` → 409
- `PATCH /api/sources/{id}` — optional `name`, `priority`, `enabled` (not `feed_url`) → 200
- `DELETE /api/sources/{id}` — remove a source (articles keep rows, `source_id` set null) → 204
- `POST /api/ingest/refresh` — non-blocking; returns sources; poll `GET /api/sources`. Seeds only when sources is empty.
- `POST /api/ingest/refresh/{id}` — selective non-blocking refresh → 202; missing → 404; disabled → 400
- `POST /api/ingest/url` with `{"url": string}`
- `GET /api/articles?preference=signal|gold|noise|none&source_id=&q=` — filters AND together
- `GET /api/articles/triage?source_id=&q=&limit=20&offset=0` — unrated queue with full text (`extracted_text`); paginated (limit max 100)
- `POST /api/articles/triage/summary` — optional body `{limit?, source_id?, q?, ollama_api_key?}`; on-demand executive brief for the unrated queue via Ollama Cloud (key resolution: non-empty `ollama_api_key` in body, else server `OLLAMA_API_KEY`; 503 when neither). Default model `gemma4:31b`; limit default 20, max 50. Response `{summary, article_ids, model, article_count}`; nothing persisted; the key is never returned
- `POST /api/ollama/test` — optional body `{ollama_api_key?}`; cheap credential probe against Ollama Cloud (`GET /v1/models`). Same key resolution as triage summary; response `{ok, message}`; key never returned (503 when neither body nor env key; 502 on reject/upstream failure)
- `GET /api/articles/{id}` — list fields plus `canonical_url`, `author`, `extracted_text`
- `PATCH /api/articles/bulk` — `{ids, preference}` (`noise` | `signal` | `gold`) → `{"updated": N}` (cap 500)
- `PATCH /api/articles/{id}` — optional triage flags, `preference`, and Hermes `ai_score` (0..1 or `null` to clear; sets `ai_scored_at`)
- `DELETE /api/articles/{id}` — remove an article → 204
- `GET /api/overview` — high-level briefing: sources, publisher `source_kinds` (Substack / WordPress / YouTube / Medium from `feed_url`), `to_review` (unrated within 14d), `stale_count` (unrated older than 14d), `processed_count` (has preference), `read_count` (`opened`), global preference KPIs
- `GET /api/stats` — per-source signal report: `signal_count` / `noise_count` / `gold_count` and gold-aware `quality` (`signal_ratio` matches `quality`)
- `GET /api/export?min_preference=&source_id=&limit=` — `{sources, articles}`; default excludes `noise`; `min_preference=signal` → signal+gold; `min_preference=gold` → gold only

**Triage cycle (two calls):** `GET /api/articles/triage` → `PATCH /api/articles/bulk`.

List/triage/detail sort by: source `priority` (high first), then `coalesce(ai_score, source_quality, 0.5)` (preference-derived per-source quality: gold=2, signal=1, noise=0), then `published_at`, then `id`. Response fields add `ai_score`, `ai_scored_at`, `source_quality`, and `rank_score`. Full refresh walks enabled sources in the same priority → quality → staleness order. Ollama Cloud (`OLLAMA_API_KEY`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL` in `.env.example`) powers `POST /api/articles/triage/summary` and `POST /api/ollama/test`; ingest does not call the model. Manual URLs have null `source_name` and `priority` (`source_quality` defaults to 0.5).

**Demo executive summary locally:** set `OLLAMA_API_KEY` in `.env` (or save a key on **Integration** — encrypted in tab `sessionStorage`; use **Test** to probe before/after save; key is sent only on summary/test requests), recreate or restart the `api` container if using compose, then `POST /api/articles/triage/summary` with Bearer token or click **Executive summary** on `/triage`.

```bash
cd src/backend
source .venv/bin/activate
pytest
```

```bash
cd src/frontend
npm test
```

Pull requests and pushes to `main` run backend pytest, frontend Vitest, Compose validate, and gitleaks in [.github/workflows/ci.yml](.github/workflows/ci.yml). After tests pass on `main`, CI publishes GHCR `:staging` and `:sha-<short>` for both images.

**Releases** are manual: GitHub Actions → [Release](.github/workflows/release.yml) → Run workflow on `main` (optional dry run). Conventional Commits on `main` drive the next version via semantic-release; nothing production-tags on push alone. A real release publishes `:vX.Y.Z`, `:X.Y.Z`, `:production`, and `:latest` for both images. InShort does not SSH, rsync, rebuild a host, or dispatch a controller deploy.

## License

MIT. See [`LICENSE`](LICENSE).
