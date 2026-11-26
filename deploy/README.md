# Deploy (production server)

One Ubuntu server runs everything that must be online 24/7: **Caddy (HTTPS) · n8n · Evolution API (WhatsApp) · concierge (A20) ·
Postgres + Redis (internal) · Uptime Kuma**. Client data, logins and logs live in **Supabase** (managed).
Claude Code agents run on the account manager's computer and, for scheduled routines, in headless mode (see the manual).

The full guide is `docs/infrastructure-manual-en.pdf` (Portuguese: `docs/manual-infraestrutura-pt-BR.pdf`).

## Quick start
```bash
# 1. On a fresh Ubuntu 24.04 server (as root), once:
git clone https://github.com/tonydzn/astoundz-ads-agents.git /opt/astoundz/astoundz-ads-agents
bash /opt/astoundz/astoundz-ads-agents/deploy/setup-server.sh <admin-user>

# 2. As <admin-user>:
cd /opt/astoundz/astoundz-ads-agents/deploy
cp .env.example .env && chmod 600 .env && nano .env      # fill in every value; secrets: openssl rand -hex 32
docker compose up -d --build
docker compose ps                                        # all services "running" / "healthy"

# 3. Nightly backup
crontab -e   # 30 2 * * *  /opt/astoundz/astoundz-ads-agents/deploy/backup.sh >> /var/log/astoundz-backup.log 2>&1
```

## Internal addresses (use these inside n8n)
| From n8n to | URL |
|---|---|
| Evolution API | `http://evolution-api:8080` (header `apikey`) |
| Concierge | `http://concierge:8090` (header `X-Concierge-Secret`) |
| Alerts webhook (from tools on the server) | `http://n8n:5678/webhook/alerts` |

Public: `https://N8N_DOMAIN` (n8n editor + webhooks). `https://WA_DOMAIN` (Evolution API) answers only the IPs in
`WA_ALLOWED_IPS` (plus Meta's webhook path); from anywhere else use the SSH tunnel:
`ssh -L 8080:localhost:8080 <admin-user>@<server>` and open http://localhost:8080/manager to scan the QR code.
Uptime Kuma is only on localhost: `ssh -L 3001:localhost:3001 <admin-user>@<server>` and open http://localhost:3001.

## Agent routines on the server (user `agents`)
```bash
0 7 * * *  cd ~/astoundz-ads-agents && claude -p "/daily-check" --output-format json | python3 tools/usage_log.py --task daily-check >> ~/daily-check.log 2>&1
0 8 * * 1  cd ~/astoundz-ads-agents && claude -p "/weekly-review" --output-format json | python3 tools/usage_log.py --task weekly-review >> ~/weekly.log 2>&1
```
Token use of every run (and of every WhatsApp reply) goes to Supabase `llm_usage`; monthly totals in the view `llm_usage_monthly`.

## Update
```bash
git pull && docker compose pull && docker compose up -d --build
```
Change `N8N_VERSION` / `EVOLUTION_IMAGE` in `.env` only after reading their release notes, and right after a backup.
