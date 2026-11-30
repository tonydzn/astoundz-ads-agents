# Astoundz Ads Agents

An AI agent team for running **Google Ads, Meta Ads and TikTok Ads** for Astoundz clients, built on
[Claude Code](https://claude.com/claude-code). It has 20 specialist agents (including a WhatsApp client assistant), an orchestrator, guarded
automations and a shared intelligence layer. A human always approves anything that spends money or
goes live.

> **Core principle:** agents *prepare, analyze and recommend*. Humans *approve and decide*.
> Autonomy is earned per agent, through measured evaluations (see `playbooks/governance.md`).

---

## What's inside

| Path | What it is |
|---|---|
| `CLAUDE.md` | Operating manual for the **A0 Orchestrator** (the main Claude Code session) |
| `.claude/agents/` | 20 specialist subagents (A1–A20) |
| `.claude/skills/` | Routines you run as slash commands: `/daily-check`, `/weekly-review`, `/meta-review`, `/google-review`, `/tiktok-review`, `/monthly-review`, `/onboard-client`, `/launch-campaign`, `/new-landing-page`, `/prospect-audit`, `/run-evals`, `/test-alert` |
| `.mcp.json` + `tools_config.yaml` | Official Google Ads MCP server, configured **read-only** |
| `playbooks/` | Governance, approval matrix, autonomy levels, naming, UTMs, QA checklist, platform specs |
| `clients/_template/` | Client workspace template (context, limits, plans, creatives, reports, action log) |
| `tools/` | Python CLIs: budget pacing, Thompson-sampling bandit, WordPress landing page builder |
| `tests/` | Unit tests for the tools |
| `learnings/` | Cross-client learning library (M1) format |
| `evals/` | Test cases and scorecard used to grade agents (M2) |
| `experiments/` | Experiment and incrementality test templates (M3) |
| `tracking/` | Server-side tracking setup guide (M4) |
| `measurement/` | CausalImpact, Meridian and PyMC-Marketing guides |
| `n8n/` | Specs for the 11 automation workflows (including the alert router and WhatsApp commands) |
| `evolution/` | Evolution API (WhatsApp) Docker setup for campaign alerts and the client assistant |
| `tools/city_pages.py`, `.claude/skills/city-pages/` | City / service-area pages at scale with a quality gate (adapted from marketingskills, MIT) |
| `third_party/` | Licenses and notices of adapted open-source work |
| `deploy/` | Production server: docker-compose (Caddy, n8n, Evolution API, concierge, Postgres, Redis, Uptime Kuma), server hardening and backups. Guide: `docs/manual-infraestrutura-pt-BR.pdf` |
| `portal/prototype/` | Clickable portal prototype (client portal, login, settings, agency admin, change history) used for layout review |
| `portal/` + `supabase/portal_auth.sql` | Client portal: architecture (self-hosted), Supabase Auth (login, recovery, invites, 2-step), roles and RLS |
| `concierge/` | A20 client WhatsApp assistant service (Python + Claude API): identification, daily recap, Q&A, guardrails |
| `config/alerts-catalog.json` + `playbooks/alerts.md` | The 25 campaign alerts, severity levels, noise rules and WhatsApp commands |
| `supabase/schema.sql` | Database schema for metrics, action log, approvals, forecasts and learnings |
| `sales/` | Prospect audit and proposal templates (M8) |
| `docs/` | Architecture, agent directory, roadmap, and the original planning PDF (pt-BR) |

## The team

| Layer | Agents |
|---|---|
| Coordinate | **A0 Orchestrator** (main session, `CLAUDE.md`) |
| Plan | A1 Client Onboarding · A2 Media Strategist · A3 Research · A15 Trends & Creators · A18 New Business |
| Create | A4 Creative & Copy · A5 Google Ads Builder · A6 Meta Ads Builder · A13 TikTok Ads Builder · A17 Landing Page & CRO · A19 WordPress Landing Builder |
| Optimize | A7 Tracking & Measurement · A8 Google Ads Optimizer · A9 Meta Ads Optimizer · A14 TikTok Ads Optimizer · A16 Experiments & Learnings |
| Prove | A10 Analyst & Reporting · A11 Lead Quality & CRM · A12 QA Guardian |
| Client-facing | **A20 Client Concierge**: WhatsApp assistant for clients (daily recap + questions about their account) |

The full directory, with responsibilities and autonomy levels, is in `docs/agent-directory.md`.

---

## Quick start

### 1. Requirements
- [Claude Code](https://docs.claude.com/en/docs/claude-code) installed and logged in
- Python 3.9+ (the tools have **no third-party dependencies**; `pytest` is only needed for tests)
- `pipx` and Python 3.11+ for the Google Ads MCP server
- Access to the agency's Google Ads MCC, Meta Business Manager and TikTok Business Center

### 2. Clone and configure
```bash
gh repo clone tonydzn/astoundz-ads-agents
cd astoundz-ads-agents
cp .env.example .env        # fill in values; .env is git-ignored
```

### 3. Connect the ad platforms

| Platform | Connector | Mode |
|---|---|---|
| Google Ads | Official `googleads/google-ads-mcp` (in `.mcp.json`) | Read-only (`tools_config.yaml`) |
| Google Ads (create/change) | Adspirer plugin, or the Google Ads API | Guarded by approvals |
| Meta Ads | Meta Ads connector (claude.ai) or Adspirer | Guarded by approvals |
| TikTok Ads | Adspirer, or the TikTok API for Business | Guarded by approvals |
| WordPress | `tools/wp_landing.py` (REST API + application password) | Drafts only; publish needs `--confirm` |

**Google Ads MCP setup (one time):**
```bash
gcloud auth application-default login \
  --scopes=https://www.googleapis.com/auth/adwords,https://www.googleapis.com/auth/cloud-platform \
  --client-id-file=/path/to/oauth-client.json
```
Then set `GOOGLE_APPLICATION_CREDENTIALS`, `GOOGLE_CLOUD_PROJECT` and `GOOGLE_ADS_LOGIN_CUSTOMER_ID`
in your shell (or `.env` loaded by your shell) and start Claude Code from the repo root. Run `/mcp` to
confirm `google-ads-mcp` is connected, then ask: *"What customers do I have access to?"*

### 4. Add your first client
```text
/onboard-client "Client Name"
```
This copies `clients/_template/` to `clients/<client-slug>/` and runs the A1 onboarding interview.
Client folders are **git-ignored by default**, so client data never leaves your machine unless you choose otherwise.

### 5. Run the routines
```text
/daily-check            # every morning: tracking, pacing, anomalies, approvals
/weekly-review          # search terms, creative fatigue, learnings, weekly report
/monthly-review         # monthly report, media plan review, agent scorecards
```

### 6. Run the tests
```bash
python3 -m pip install pytest
python3 -m pytest -q
```

---

## Campaign alerts (WhatsApp)

Agents raise alerts from a catalog of 25 (`playbooks/alerts.md`) with `tools/send_alert.py`. **n8n** routes them (severity,
dedupe, reminders) and **Evolution API** delivers them, **24/7, only to the client's account manager** on WhatsApp, **in English**. Every alert is also
**logged in the client portal** (Supabase `alerts`; internal operational alerts excluded). The team can reply `OK`,
`APPROVE`, `REJECT`, `STATUS`, … from WhatsApp.

```text
agents / checks → tools/send_alert.py → n8n workflow 9 → Evolution API → WhatsApp DM to the client's account manager
                                               └→ Supabase alerts → client portal log
WhatsApp replies → Evolution webhook → n8n workflow 10 → approvals / acknowledgements
```
Setup: `evolution/README.md` (server, dedicated number, account managers, webhook), then `/test-alert`.

## Client assistant on WhatsApp (A20)

Clients message a dedicated WhatsApp number. The `concierge/` service identifies them by phone number, sends a **daily recap of
yesterday** in English, and answers questions about spend, costs and results. It's always **positive and calm**, always
shows the team's **daily work on the account** (from real action-log entries), and **never invents or hides numbers**. Guardrails check
every reply before it's sent. New clients start in **shadow mode** (drafts go to the account manager). Details: `concierge/README.md`.

## Safety model (short version)

- Campaigns are **always created paused**. Activation needs human approval after QA (A12).
- Budget changes up to **±20%** inside the monthly cap can be automatic (and are logged). Larger changes need approval.
- **No agent can exceed a client's monthly cap.** At 100% of the cap, the client's campaigns are **paused automatically** and a P1 alert goes out.
- The Google Ads MCP server is **read-only** here. Its own mutate tools also require a propose-and-confirm checksum.
- The WordPress builder only creates **drafts** and only edits pages it created. Theme, plugins and menus are off-limits.
- Every action is logged in `clients/<client>/action-log/` (and in Supabase when it's connected).

Full rules: `playbooks/governance.md`.

## Roadmap

A 6-month rollout plan, from foundation to scale, is in `docs/roadmap.md`.
