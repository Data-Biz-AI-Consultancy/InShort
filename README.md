# InShort

Agent-first newsletter ingest API. One Postgres database is one tenant. Hermes agents and the thin HTTP CLI are the primary clients. Next.js shells under `src/frontend` are optional and currently ahead of the minimal schema.

## Agent-first online MVP

| Piece | Role |
| --- | --- |
| Hetzner **CAX11** (Ubuntu **ARM64**) | One VM runs compose for **api** + **postgres** (+ **caddy** for TLS) |
| Public URL | Pilot: `https://inshort.databizaitech.com` (Caddy); API on loopback `127.0.0.1:8010` |
| Database | Postgres database **`InShort`**, schema **`InShort`** (not `public`); tables: `sources`, `articles` only |
| Bearer token | `Authorization: Bearer <API_TOKEN>` on every `/api/*` route; `GET /health` stays open (no error details) |
| [src/backend/app/cli.py](src/backend/app/cli.py) | JSON CLI over HTTP — [scripts/inshort](scripts/inshort) from repo root |

Deploy secrets (`DATABASE_URL`, `API_TOKEN`, etc.) live in the server environment or compose env files. They are not committed.

**Hetzner pilot:** see [deploy/hetzner.md](deploy/hetzner.md) and [docker-compose.prod.yml](docker-compose.prod.yml) (`REQUIRE_API_TOKEN=1`, TLS profile, `EXPOSE_DOCS=1`). OpenAPI: [https://inshort.databizaitech.com/docs](https://inshort.databizaitech.com/docs).

Outbound RSS/page fetches allow only public `http`/`https` targets (no private, link-local, or metadata addresses), re-check redirects, and cap response bodies.

### CLI

```bash
export INSHORT_BASE_URL=http://localhost:8010
export API_TOKEN=your-token

python -m app.cli health
python -m app.cli refresh
python -m app.cli refresh-source 1
python -m app.cli sources
python -m app.cli source-add "Data Biz" https://jimmypang.substack.com/feed --priority high
python -m app.cli source-patch 1 --name "Data Biz AI" --priority high
python -m app.cli source-delete 1
python -m app.cli articles --preference useful --source-id 1 --q documentation
python -m app.cli triage --limit 20 --offset 0
python -m app.cli prefer-bulk 1 2 3 useful
python -m app.cli prefer 42 gold
python -m app.cli stats
python -m app.cli article 42
python -m app.cli prefer 42 useful
python -m app.cli export --min-preference gold --limit 5
python -m app.cli article-delete 42
```



After `refresh`, poll `sources` until `ingest_status` is `ready` or `failed`. On the pilot, set `INSHORT_BASE_URL=https://inshort.databizaitech.com`.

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

`GET http://localhost:8010/health` returns `{"status":"ok"}` when Postgres accepts connections. Startup creates schema `InShort` with `sources` and `articles` only. Local `/docs` is on unless `REQUIRE_API_TOKEN=1` or `EXPOSE_DOCS=0`.

Local credentials: user `inshort`, password `inshort`, database `InShort`, schema `InShort`, port `5432`. The default `public` schema is dropped on API startup and on fresh Postgres volumes ([docker/postgres/init/00-inshort-schema.sql](docker/postgres/init/00-inshort-schema.sql)).

## Layout

- [src/backend/app/models.py](src/backend/app/models.py) — schema `InShort`: `sources`, `articles`
- [src/backend/app/main.py](src/backend/app/main.py) — health + agent API
- [src/backend/app/url_safety.py](src/backend/app/url_safety.py) — SSRF checks for outbound fetches
- [src/backend/app/cli.py](src/backend/app/cli.py) — HTTP CLI
- [src/backend/app/feeds.py](src/backend/app/feeds.py) — verified feed seed
- [docker-compose.yml](docker-compose.yml) — containers `api` + `postgres`
- [AGENTS.md](AGENTS.md) — vibe-coding rules
- [.agents/skills/inshort-pilot/SKILL.md](.agents/skills/inshort-pilot/SKILL.md) — run and extend

## API

**Auth:** `Authorization: Bearer <API_TOKEN>` on `/api/*` when set. `GET /health` is open.

- `GET /api/sources` — `ingest_status`: `pending` | `fetching` | `ready` | `failed`
- `POST /api/sources` — add a feed `{name, feed_url, priority?, enabled?}` → 201; duplicate `feed_url` → 409
- `PATCH /api/sources/{id}` — optional `name`, `priority`, `enabled` (not `feed_url`) → 200
- `DELETE /api/sources/{id}` — remove a source (articles keep rows, `source_id` set null) → 204
- `POST /api/ingest/refresh` — non-blocking; returns sources; poll `GET /api/sources`. Seeds only when sources is empty.
- `POST /api/ingest/refresh/{id}` — selective non-blocking refresh → 202; missing → 404; disabled → 400
- `POST /api/ingest/url` with `{"url": string}`
- `GET /api/articles?preference=useful|gold|not_useful|none&source_id=&q=` — filters AND together
- `GET /api/articles/triage?source_id=&q=&limit=20&offset=0` — unrated queue with full text (`extracted_text`); paginated (limit max 100)
- `GET /api/articles/{id}` — list fields plus `canonical_url`, `author`, `extracted_text`
- `PATCH /api/articles/bulk` — `{ids, preference}` (`not_useful` | `useful` | `gold`) → `{"updated": N}` (cap 500)
- `PATCH /api/articles/{id}` — optional `opened`, `skipped`, `save_worthy`, `share_worthy`, `preference` (`not_useful` | `useful` | `gold`)
- `DELETE /api/articles/{id}` — remove an article → 204
- `GET /api/stats` — vault signal report: global `useful_pct` / `not_useful_pct` plus per-source `signal_ratio`
- `GET /api/export?min_preference=&source_id=&limit=` — `{sources, articles}`; default excludes `not_useful`; `min_preference=useful` → useful+gold; `min_preference=gold` → gold only

**Triage cycle (two calls):** `GET /api/articles/triage` → `PATCH /api/articles/bulk`.

Article list items include `id`, `title`, `source_name`, `published_at`, `capture_status`, `capture_note`, `priority`, the four triage flags, `preference`, and `preference_at`. Triage and detail also include `canonical_url`, `author`, and `extracted_text`. Manual URLs have null `source_name` and `priority`.

```bash
cd src/backend
source .venv/bin/activate
pytest
```

Pull requests and pushes to `main` run the same suite in [.github/workflows/ci.yml](.github/workflows/ci.yml).

**Releases** are manual: GitHub Actions → [Release](.github/workflows/release.yml) → Run workflow on `main` (optional dry run / skip deploy). Conventional Commits on `main` drive the next version via semantic-release; nothing publishes on push alone. After a real release, the same workflow deploys to the Hetzner pilot with `--profile tls` (see [deploy/hetzner.md](deploy/hetzner.md) for `HETZNER_*` secrets, including pinned `HETZNER_SSH_KNOWN_HOSTS`).
