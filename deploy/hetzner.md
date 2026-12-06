# Deploy InShort on Hetzner (CAX11 pilot)

Target: **CAX11** (2 vCPU / 4 GB / ARM64), Ubuntu LTS ARM64, Docker Compose.

**Pilot:** `https://inshort.databizaitech.com` — Caddy terminates TLS on **80/443**, the API binds **127.0.0.1:8010**, OpenAPI at `/docs` (`EXPOSE_DOCS=1`). Agents use the Bearer token from the host `.env` on `/api/*`. The optional Next.js UI (+ `/bff`) is served by the `web` service behind **Caddy basic auth**.

## 1. Create the server

1. Hetzner Cloud → New server → **CAX11**, location FSN1 / NBG1 / HEL1.
2. Image: **Ubuntu 24.04** (ARM64).
3. Add your SSH key. Note the public IPv4.

## 2. Firewall

Cloud Firewall (or ufw on the box):

| Port | When |
| --- | --- |
| 22/tcp | SSH |
| 80 + 443/tcp | Caddy / Let’s Encrypt (default) |
| 8010/tcp | **Do not** open publicly when TLS is on |

Do **not** open 5432. Keep 8010 closed to the world once Caddy is up.

## 3. Install Docker

```bash
ssh root@YOUR_IP
apt update && apt install -y ca-certificates curl
curl -fsSL https://get.docker.com | sh
```

## 4. Clone and configure

```bash
git clone https://github.com/Data-Biz-AI-Consultancy/InShort.git
cd InShort
git checkout main
cp .env.production.example .env
nano .env   # POSTGRES_PASSWORD, API_TOKEN, INSHORT_DOMAIN, UI_BASIC_*
```

Set at least (TLS / Release recreate of `web` + `caddy` **requires** the UI basic-auth pair — compose will refuse to start Caddy without them):

```bash
API_HOST_BIND=127.0.0.1
INSHORT_DOMAIN=inshort.databizaitech.com
EXPOSE_DOCS=1
UI_BASIC_USER=inshort
UI_BASIC_PASSWORD_HASH=…   # required; see hash step below
```

Generate the UI password hash and put it in `.env` with `$` escaped as `$$` for Compose:

```bash
docker run --rm caddy:2.10.2 caddy hash-password --plaintext 'your-ui-password'
# Then: UI_BASIC_PASSWORD_HASH=$$2a$$14$$…
```

Leave `ALLOWED_ORIGINS` empty — the browser talks same-origin `/bff`, which injects `API_TOKEN` server-side.

## 5. DNS then TLS

Point an **A** (and optional **AAAA**) record for `INSHORT_DOMAIN` at the server IP **before** requesting certificates (e.g. Squarespace custom DNS: host `inshort` → server IPv4).

```bash
docker compose -f docker-compose.prod.yml --profile tls up -d --build
curl -fsS https://$INSHORT_DOMAIN/health
curl -fsS -H "Authorization: Bearer YOUR_API_TOKEN" https://$INSHORT_DOMAIN/api/sources
```

Open the UI at `https://$INSHORT_DOMAIN/` (browser prompts for `UI_BASIC_USER` / password). Hermes and the CLI keep using Bearer on `/api/*` without basic auth.

OpenAPI: `https://$INSHORT_DOMAIN/docs` when `EXPOSE_DOCS=1`.

### HTTP-only fallback (no Caddy)

Only without a domain: set `API_HOST_BIND=0.0.0.0`, clear `INSHORT_DOMAIN`, open **8010/tcp**, omit `--profile tls`, and call `http://YOUR_IP:8010`. The `web` service is under the `tls` profile only.

## 6. Agent config

- Base URL: `https://inshort.databizaitech.com` (or your `INSHORT_DOMAIN`)
- Header: `Authorization: Bearer <API_TOKEN>`
- Loop: add source → refresh → poll sources → list/patch articles
- Outbound feed/article fetches reject private/link-local/metadata targets and cap body size
- UI/BFF is separate: basic auth for humans; do not put `API_TOKEN` in the browser

## 7. Release pipeline deploy (GitHub Actions)

The manual [Release](../.github/workflows/release.yml) workflow deploys `main` to this host after a successful (non–dry-run) semantic-release, unless `skip_deploy` is set.

Repo **Actions secrets** (Settings → Secrets and variables → Actions):

| Secret | Required | Notes |
| --- | --- | --- |
| `HETZNER_HOST` | yes | Public IPv4 (or hostname) |
| `HETZNER_SSH_PRIVATE_KEY` | yes | Private key whose public half is in `authorized_keys` on the server |
| `HETZNER_SSH_KNOWN_HOSTS` | yes | Pinned host key lines (no per-run `ssh-keyscan`) |
| `HETZNER_SSH_USER` | no | Defaults to `root` (non-root deploy user can come later) |
| `HETZNER_DEPLOY_PATH` | no | Defaults to `/opt/InShort` |

Generate the known_hosts secret once (from a trusted network):

```bash
ssh-keyscan -H YOUR_HETZNER_IP
```

Paste the full output into `HETZNER_SSH_KNOWN_HOSTS`. Rotate it if the server host key changes.

The job rsyncs the repo (never `.env`) and deploys from host `.env`: with a real `INSHORT_DOMAIN` it recreates `api` + `web` + `caddy` under `--profile tls` (host `.env` must already define non-empty `UI_BASIC_USER` and `UI_BASIC_PASSWORD_HASH`; the workflow preflights those before compose); otherwise it recreates `api` only (HTTP on 8010). Health check: `http://127.0.0.1:8010/health`.

## 8. Clone prod DB to a developer laptop

Postgres stays closed on the firewall. From a machine with SSH access and local compose postgres running, use [scripts/db-clone-from-prod](../scripts/db-clone-from-prod):

```bash
export HETZNER_HOST=YOUR_IP   # or INSHORT_SSH_HOST
# optional: HETZNER_SSH_USER, HETZNER_DEPLOY_PATH, HETZNER_SSH_IDENTITY
./scripts/db-clone-from-prod
```

That dumps schema `InShort` inside the remote `postgres` container and restores into local (overwrites local sources/articles). Production passwords are never copied into the repo; the remote dump uses container env from the host `.env`.
