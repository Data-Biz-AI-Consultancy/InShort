# Deploy InShort on Hetzner (CAX11 pilot)

Target: **CAX11** (2 vCPU / 4 GB / ARM64), Ubuntu LTS ARM64, Docker Compose.

HTTPS is the default public path: Caddy terminates TLS on **80/443**, the API binds **127.0.0.1:8010**, and agents use `https://<INSHORT_DOMAIN>` with the existing Bearer token.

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
nano .env   # POSTGRES_PASSWORD, API_TOKEN, INSHORT_DOMAIN
```

Set at least:

```bash
API_HOST_BIND=127.0.0.1
INSHORT_DOMAIN=inshort.example.com
EXPOSE_DOCS=0
```

## 5. DNS then TLS

Point an **A** (and optional **AAAA**) record for `INSHORT_DOMAIN` at the server IP **before** requesting certificates.

```bash
docker compose -f docker-compose.prod.yml --profile tls up -d --build
curl -fsS https://$INSHORT_DOMAIN/health
curl -fsS -H "Authorization: Bearer YOUR_API_TOKEN" https://$INSHORT_DOMAIN/api/sources
```

`/docs` and `/openapi.json` are off in prod unless you set `EXPOSE_DOCS=1`.

### Emergency HTTP-only (no Caddy)

Only if DNS/TLS is not ready: set `API_HOST_BIND=0.0.0.0`, open **8010/tcp**, omit `--profile tls`, and call `http://YOUR_IP:8010`. Prefer switching to TLS as soon as the name resolves.

## 6. Agent config

- Base URL: `https://INSHORT_DOMAIN`
- Header: `Authorization: Bearer <API_TOKEN>`
- Loop: add source → refresh → poll sources → list/patch articles
- Outbound feed/article fetches reject private/link-local/metadata targets and cap body size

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

The job rsyncs the repo (never `.env`) and runs:

```bash
docker compose -f docker-compose.prod.yml --profile tls up -d --build --force-recreate api caddy
curl -fsS http://127.0.0.1:8010/health
```

Host `.env` must already have `INSHORT_DOMAIN` and `API_HOST_BIND=127.0.0.1` for that compose command to serve HTTPS correctly.
