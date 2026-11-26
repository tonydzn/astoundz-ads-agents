# n8n automation

**Rule of thumb:** if a task is always the same, it's an n8n workflow. If it needs judgment, it's an agent.

## Hosting
Self-host n8n on an agency server (Docker on a VPS or cloud) so it runs 24/7 and client data stays with Astoundz.
n8n Cloud is a simpler alternative. **Don't run it on a laptop.**

```bash
docker volume create n8n_data
docker run -d --name n8n --restart unless-stopped -p 5678:5678 \
  -e N8N_HOST=n8n.your-domain.com -e N8N_PROTOCOL=https -e WEBHOOK_URL=https://n8n.your-domain.com/ \
  -e GENERIC_TIMEZONE=America/Chicago -v n8n_data:/home/node/.n8n docker.n8n.io/n8nio/n8n
```
Put it behind HTTPS (reverse proxy), enable user management and 2FA, and keep all credentials in the n8n credential vault.

n8n can also expose workflows as MCP tools (MCP Server Trigger node), so the agents can call them directly.

## Workflows

| # | Workflow | Trigger | What it does | Agent | Phase |
|---|---|---|---|---|---|
| 1 | Real-time leads | Webhook from Meta/Google/TikTok lead forms and Gravity Forms | Normalize the lead → CRM (with UTMs and click IDs) → Supabase `leads` (display name "Linda P." only, tracked source, area, `heard_about` from the form/CRM; no phone or email) → notify the client → ask A11 to classify it | A11 | 2 |
| 2 | Scheduled routines | Cron (07:00 daily, Mon weekly, 1st monthly) | Trigger the `/daily-check`, `/weekly-review` and `/monthly-review` runs | A0 | 3 |
| 3 | Alerts | *(replaced by workflow 9)* | Agents and checks send alerts to workflow 9 | A7, A10 | — |
| 4 | Approvals | Agent posts an approval request | Message with Approve/Reject buttons → callback → executes or cancels, and logs the decision | A0, A12 | 3 |
| 5 | Data sync | Daily 03:00 | Pull Google/Meta/TikTok/GA4 metrics → Supabase `daily_metrics` (campaign level) + `ad_daily_metrics`, `ads` (name, type, thumbnail copied to Supabase Storage) and `ad_period_stats` (reach, frequency, impression share per standard period) → then `POST http://concierge:8090/snapshots` (header `X-Concierge-Secret`) to build the daily client snapshots every agent reads | A10, A16 | 2 |
| 6 | Offline conversions | CRM stage change (qualified/won) | Send the conversion (with value and click ID) back to Google, Meta and TikTok | A7, A11 | 3 |
| 7 | Onboarding | Briefing form submitted | Create the client folder/tasks, request accounts access, notify A1 | A1 | 4 |
| 8 | Portal refresh | After workflow 5 | Refresh the portal views and attach the weekly report data | A10 | 4 |
| 9 | **Alert router** | Webhook `POST /webhook/alerts` + crons | Validate → dedupe → route to the client's account manager → format → send through Evolution API → log in Supabase (portal) → reminders; daily/weekly digests | All | 2 |
| 10 | **WhatsApp commands** | Evolution webhook `POST /webhook/wa-commands` | OK / RESOLVED / APPROVE / REJECT / STATUS / MUTE / HELP from allow-listed numbers | A0, A12 | 3 |
| 11 | **Channel health** | Cron every 5 min + daily 04:30 | Evolution `connectionState` + daily self-test; email the manager if WhatsApp is down. At 04:30 CT: `POST http://concierge:8090/snapshots/check` (raises AL-28 if any client's daily data is missing) | — | 2 |
| 14 | **Intraday guard** | Cron every 60 min (30 for clients over $20k/month) | Per client and platform: today's spend, daily budget, impressions in the last 6h per campaign, account status, billing, disapproved/active ads, tracking check → upsert Supabase `intraday_status` → `POST http://concierge:8090/guard` → execute each returned `pause_all` (pause every campaign of that platform account) and log it in `action_log`. No AI | A0 | 2 |
| 12 | **Client assistant (inbound)** | Evolution webhook of instance `astoundz-clients` | Relay client messages to the concierge service and send its replies | A20 | 4 |
| 13 | **Client daily recap** | Cron 08:00 America/Chicago | Ask the concierge service for each client's recap and send it | A20 | 4 |

## Alert workflows in detail (approved design: `playbooks/alerts.md`)

**Credentials in n8n:** `Evolution API` (Header Auth, header `apikey`), `Supabase` (service role), `SMTP` (fallback),
`Alert webhook secret` (header `X-Alert-Secret`, checked on both webhooks).

### Workflow 9 — Alert router
1. **Webhook** `POST /webhook/alerts`. Reject if `X-Alert-Secret` is wrong (401).
2. **Validate** against `config/alerts-catalog.json` (code exists, severity allowed). Invalid → AL-23 internally.
3. **Resolve client** slug → `clients.id`.
4. **Dedupe:** look for an open/acknowledged alert with the same `dedupe_key`.
   Found → `occurrences + 1`, log an `alert_events` 'suppressed' row, stop. Not found → insert into `alerts` (the portal log).
5. **Route:** the recipient is the client's **account manager only**: the active `alert_recipients` person whose `client_id`
   matches and whose `receives` contains the severity (and `muted_until` has passed, except for P1). No group, no other people.
   If the client has no active manager → email the agency admin (AL-23, internal) and still log the alert for the portal.
6. **Timing:** P1 and P2 **immediately, 24/7** (no quiet hours) · P3 → daily digest 08:00 · P4 → weekly digest Monday 08:00
   (America/Chicago). Grouping: P2 for the same client within 10 min → one message. Rate limit: 10/hour per manager.
7. **Format** (English, ≤ 12 lines, emoji by level), as in `playbooks/alerts.md`.
8. **Send:** HTTP Request `POST {EVOLUTION_API_URL}/message/sendText/{EVOLUTION_INSTANCE}` with body
   `{"number": "<jid>", "text": "<message>"}`. Log 'sent' (or 'failed' → retry 3× → email fallback for P1).
9. **Reminders (cron, every 5 min):** P1 still `open` (no OK) → WhatsApp reminder to the same manager every 30 min, and after
   30 min also an email to the same manager (log 'reminder'). P2 → one reminder after 4h without OK.
10. **Auto-resolve:** agents send the same `dedupe_key` with `--action-taken resolved` (or the check passes) → status `resolved`, "✅ Resolved" message.
11. **Digests (cron):** 08:00 daily and Monday 08:00 weekly, **one per account manager** with only their clients (pacing, N3 actions, P3/P4 alerts, pending approvals).
12. **Error branch:** any failure → email the manager (it can't rely only on WhatsApp).

### Workflow 10 — WhatsApp commands
1. **Webhook** `POST /webhook/wa-commands` (set on the Evolution instance; events `MESSAGES_UPSERT`, `CONNECTION_UPDATE`). Check the secret header.
2. Ignore messages sent by the instance itself (`fromMe`) and anything that isn't text.
3. Sender (`remoteJid` of the DM) must be an active account manager in `alert_recipients` with `allow_commands`, and the command
   must refer to one of **their own clients** (or an alert/approval of their clients). Otherwise log and ignore.
4. Parse: `OK|RESOLVED|APPROVE|REJECT|STATUS|MUTE|HELP` + arguments (case-insensitive).
5. `APPROVE/REJECT <code>`: sender must be that client's account manager with `can_approve`; `approvals.short_code` must be pending and not expired (24h).
   Update `approvals`, notify the orchestrator (A0) to execute or cancel, and log it. Only queue items (budget, pauses, adjustments) are approvable here.
6. `STATUS <client>`: read MTD spend, forecast and open alerts from Supabase.
7. Reply in the same chat confirming the action; log an `alert_events` 'command' row.

### Workflow 12 — Client assistant (inbound)
1. **Webhook** `POST /webhook/client-inbound` (set on Evolution instance `astoundz-clients`, event `MESSAGES_UPSERT`; check the secret header).
2. Ignore `fromMe`, group messages (`@g.us`) and non-text messages (reply once: "I can read text messages only 🙂").
3. **HTTP Request** `POST http://concierge:8090/inbound` with header `X-Concierge-Secret` and body `{"from": remoteJid, "text": message}`.
4. For each item in `deliver`: `POST {EVOLUTION_API_URL}/message/sendText/{instance}` where `instance` = `astoundz-clients`
   (item.instance = 'clients') or `astoundz-alerts` (item.instance = 'alerts', drafts to the manager in shadow mode). Body `{"number": item.to, "text": item.text}`.
5. Error branch: if the service fails, send the client "Thanks! Your account manager will get back to you shortly 🙂" and raise AL-26.

### Workflow 13 — Client daily recap
1. **Cron** 08:00 America/Chicago (the service computes "yesterday" per client timezone; add more crons if clients span time zones).
2. Make sure workflow 5 (data sync) finished today; if not, wait or retry at 08:30 (never send a recap built on stale data).
3. `POST http://concierge:8090/daily-reports` → send each `deliver` item as in workflow 12, step 4, with ~2 seconds between messages.
4. With the official Cloud API: send the approved recap **template** instead, and send the full text when the client replies `REPORT`.

### Workflow 11 — Channel health
Every 5 min `GET {EVOLUTION_API_URL}/instance/connectionState/{EVOLUTION_INSTANCE}`. If the state isn't `open` for 2 consecutive
checks → email the manager (P1, AL-23). Daily at 07:55, send AL-00 to itself through workflow 9 and check it was logged.

## Conventions
- Export every workflow as JSON into `n8n/workflows/<nn>-<name>.json` and commit it (credentials are not included in exports).
- Every workflow has an error branch that notifies the manager.
- Any workflow that writes to ad accounts or client data needs A12 review and manager approval before activation.
