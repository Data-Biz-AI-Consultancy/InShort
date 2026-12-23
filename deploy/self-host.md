# Self-host InShort

InShort publishes container images and does not deploy itself. Pull pinned GHCR tags and run Compose. The Data Biz hosted instance is deployed by a private controller; this document is the generic self-host path.

Images:

- `ghcr.io/data-biz-ai-consultancy/inshort` (API)
- `ghcr.io/data-biz-ai-consultancy/inshort-web` (UI)

Pin `INSHORT_IMAGE_TAG` and `INSHORT_WEB_IMAGE_TAG` to a released `vX.Y.Z`. Compose may fall back to `:production`; treat that as a floating alias only.

## Prerequisites

- Docker Engine with Compose
- DNS for your hostname if you use the optional `tls` profile
- Secret **names** from [`.env.production.example`](../.env.production.example) — never commit real values

Postgres is unpublished. Keep port 5432 closed.

Create the shared Docker network once (required by [`docker-compose.prod.yml`](../docker-compose.prod.yml)):

```bash
docker network create jager_network || true
```

## Pull and start

```bash
git clone https://github.com/Data-Biz-AI-Consultancy/InShort.git
cd InShort
cp .env.production.example .env
# Set POSTGRES_PASSWORD, API_TOKEN, and pin:
#   INSHORT_IMAGE_TAG=vX.Y.Z
#   INSHORT_WEB_IMAGE_TAG=vX.Y.Z

docker compose -f docker-compose.prod.yml pull
docker compose -f docker-compose.prod.yml up -d
curl -fsS http://127.0.0.1:8010/health
curl -fsS -H "Authorization: Bearer YOUR_API_TOKEN" http://127.0.0.1:8010/api/sources
```

On this path InShort does **not** bind 80/443. A reverse proxy on `jager_network` can reach `inshort-api:8010` and `inshort-web:3000`. The API also binds `127.0.0.1:8010` for smoke tests.

Leave `ALLOWED_ORIGINS` empty — the browser talks same-origin `/bff`, which injects `API_TOKEN` server-side.

## Optional OSS TLS profile

Use this only when InShort itself should terminate TLS (self-host without an external controller proxy). Caddy then binds **80/443**.

Set in `.env`:

```bash
API_HOST_BIND=127.0.0.1
INSHORT_DOMAIN=inshort.example.com
EXPOSE_DOCS=1
UI_BASIC_USER=inshort
UI_BASIC_PASSWORD_HASH=…
```

Generate the UI password hash and escape `$` as `$$` for Compose:

```bash
docker run --rm caddy:2.10.2 caddy hash-password --plaintext 'your-ui-password'
# Then: UI_BASIC_PASSWORD_HASH=$$2a$$14$$…
```

Point an **A** (and optional **AAAA**) record for `INSHORT_DOMAIN` at the host before requesting certificates.

```bash
docker compose -f docker-compose.prod.yml --profile tls pull
docker compose -f docker-compose.prod.yml --profile tls up -d
curl -fsS https://inshort.example.com/health
curl -fsS -H "Authorization: Bearer YOUR_API_TOKEN" https://inshort.example.com/api/sources
```

Open the UI at `https://inshort.example.com/` (browser prompts for `UI_BASIC_USER` / password). Agents and the CLI keep Bearer on `/api/*` without basic auth. Caddy config: [`deploy/Caddyfile`](Caddyfile).

OpenAPI: `https://inshort.example.com/docs` when `EXPOSE_DOCS=1`.

Do **not** open 5432. Keep 8010 closed to the world once Caddy is up.

### HTTP-only fallback (no Caddy)

Only without a domain: set `API_HOST_BIND=0.0.0.0`, clear `INSHORT_DOMAIN`, open **8010/tcp**, omit `--profile tls`, and call `http://YOUR_HOST:8010`. Prefer TLS or a controller proxy in production.

## Agent config

- Base URL: `https://inshort.example.com` (or your reverse-proxy URL)
- Header: `Authorization: Bearer <API_TOKEN>`
- Loop: add source → refresh → poll sources → list/patch articles
- Outbound feed/article fetches reject private/link-local/metadata targets and cap body size
- UI/BFF is separate: basic auth for humans on the TLS profile; do not put `API_TOKEN` in the browser

## Clone production data to a developer laptop

Postgres stays closed. From a machine with SSH access and local compose postgres running, use [`scripts/db-clone-from-prod`](../scripts/db-clone-from-prod):

```bash
docker compose up -d postgres
export INSHORT_SSH_HOST=your.host.example
# optional: INSHORT_SSH_USER, INSHORT_DEPLOY_PATH, INSHORT_SSH_IDENTITY
./scripts/db-clone-from-prod
```

That dumps schema `InShort` inside the remote `postgres` compose service and restores into local (overwrites local sources/articles). Production passwords stay on the remote host.
