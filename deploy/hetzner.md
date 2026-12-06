# Deploy InShort on Hetzner (CAX11 pilot)

Target: **CAX11** (2 vCPU / 4 GB / ARM64), Ubuntu LTS ARM64, Docker Compose.

## 1. Create the server

1. Hetzner Cloud → New server → **CAX11**, location FSN1 / NBG1 / HEL1.
2. Image: **Ubuntu 24.04** (ARM64).
3. Add your SSH key. Note the public IPv4.

## 2. Firewall

Cloud Firewall (or ufw on the box):

| Port | When |
| --- | --- |
| 22/tcp | SSH |
| 8010/tcp | API without TLS |
| 80 + 443/tcp | Only if using Caddy (`--profile tls`) |

Do **not** open 5432.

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
git checkout main   # or the deploy branch
cp .env.production.example .env
nano .env   # set POSTGRES_PASSWORD and API_TOKEN (openssl rand -hex 32)
```

## 5. Start (no domain yet)

```bash
docker compose -f docker-compose.prod.yml up -d --build
curl http://YOUR_IP:8010/health
curl -H "Authorization: Bearer YOUR_API_TOKEN" http://YOUR_IP:8010/api/sources
```

OpenAPI for agents: `http://YOUR_IP:8010/docs`

## 6. Optional TLS (domain pointed at the server)

In `.env`:

```bash
API_HOST_BIND=127.0.0.1
INSHORT_DOMAIN=inshort.example.com
```

DNS: A record → server IP. Then:

```bash
docker compose -f docker-compose.prod.yml --profile tls up -d --build
curl https://inshort.example.com/health
```

## 7. Agent config

- Base URL: `http://YOUR_IP:8010` or `https://INSHORT_DOMAIN`
- Header: `Authorization: Bearer <API_TOKEN>`
- Loop: add source → refresh → poll sources → list/patch articles (see `/docs`)

## 8. Release pipeline deploy (GitHub Actions)

The manual [Release](../.github/workflows/release.yml) workflow deploys `main` to this host after a successful (non–dry-run) semantic-release, unless `skip_deploy` is set.

Repo **Actions secrets** (Settings → Secrets and variables → Actions):

| Secret | Required | Notes |
| --- | --- | --- |
| `HETZNER_HOST` | yes | Public IPv4 (or hostname) |
| `HETZNER_SSH_PRIVATE_KEY` | yes | Private key whose public half is in `authorized_keys` on the server |
| `HETZNER_SSH_USER` | no | Defaults to `root` |
| `HETZNER_DEPLOY_PATH` | no | Defaults to `/opt/InShort` |

The job rsyncs the repo (never `.env`) and runs `docker compose -f docker-compose.prod.yml up -d --build --force-recreate api`, then checks `http://127.0.0.1:8010/health`.
