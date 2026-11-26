# A20 Client Concierge (WhatsApp)

A WhatsApp assistant for **clients**. It identifies the client by phone number, sends a **daily recap of the previous day**
in English, and answers questions about their account (spend, costs, clicks, conversions, ROAS, pacing, what the team did).
It always sounds **positive and calm** and always shows that the agency is **actively adjusting the account every day**,
while **never inventing or hiding numbers**.

```text
Client WhatsApp ─► Evolution API (instance "astoundz-clients") ─► n8n workflow 12 ─► POST /inbound ─► concierge service
                                                                                     │  identify phone → client(s)
                                                                                     │  facts from Supabase (yesterday, MTD, team actions)
                                                                                     │  Claude (claude-opus-5-5) → guardrails → retry/fallback
n8n workflow 12 ◄── {"deliver": [...]} ◄──────────────────────────────────────────────┘
   └► sendText via Evolution ("clients" instance; in shadow mode the draft goes to the manager via the "alerts" instance)
n8n workflow 13 (cron 08:00) ─► POST /daily-reports ─► same pipeline for every client in shadow/live mode
Everything is logged in Supabase `concierge_messages` and shown in the client portal.
```

## Why it's built this way
- **Facts first, model second.** Numbers are computed deterministically (`core.build_daily_facts`) from synced platform data.
  The model only writes the words. It can't fetch or invent data.
- **Guardrails after the model** (`core.check_reply`): every `$` amount and `%` in a reply must exist in the facts. Alarming words,
  internal jargon, other clients' names, emails/phones and guarantees are blocked. One retry, then a safe fallback + AL-26 to the manager.
- **"The team is adjusting daily" must be true:** the assistant can only cite action-log entries that have a `client_summary`.
  `/daily-check` records the daily review of each account with a client summary, so the claim is backed by the log.
- **Single API call per message** (no agent loop): cheaper, faster and easier to control. Uses the Anthropic Python SDK with prompt caching
  on the static system prompt and the server-side refusal fallback (`fallbacks: "default"`) enabled.

## Setup
1. **Supabase:** run `supabase/schema.sql` (adds `client_contacts`, `concierge_messages`, `concierge_flags`, and client fields
   `monthly_plan_usd`, `target_cpa_usd`, `target_roas`, `timezone`, `concierge_mode`).
   Register each client contact (`client_contacts`: name, phone in E.164, consent date) and the account manager (`alert_recipients`).
2. **Evolution API:** create a second instance **`astoundz-clients`** on a separate number (see `evolution/README.md` §7). Keep it
   separate from the alerts number, so a problem with one channel doesn't take down the other.
3. **Service:**
   ```bash
   docker build -f concierge/Dockerfile -t astoundz-concierge .
   docker run -d --name concierge --restart unless-stopped -p 127.0.0.1:8090:8090 \
     -e ANTHROPIC_API_KEY=... -e SUPABASE_URL=... -e SUPABASE_SERVICE_ROLE_KEY=... \
     -e CONCIERGE_SECRET=... -e ALERTS_WEBHOOK_URL=... -e ALERTS_WEBHOOK_SECRET=... astoundz-concierge
   ```
   Optional: `CONCIERGE_MODEL` (default `claude-sonnet-5-5`), `CONCIERGE_ESCALATION_MODEL` (default `claude-opus-5-5`, used only
   to rewrite a draft that failed the guardrails), `CONCIERGE_EFFORT_CHAT` (default `medium`), `CONCIERGE_EFFORT_REPORT` (default `low`).
4. **n8n:** build workflows 12 and 13 (`n8n/README.md`).
5. **Rollout per client:** `concierge_mode = 'shadow'` for 2 weeks (drafts go to the account manager on WhatsApp) → review → `'live'`.

## Token use (approved 2026-11-26)
- Recaps run at low effort and answers at medium on Sonnet; Opus is used only for the guardrail rewrite.
  Watch the edit rate in shadow mode before going live: if managers edit more than 10% of drafts, set `CONCIERGE_MODEL=claude-opus-5-5`.
- `REPORT` on a day the recap was already sent resends that recap (no new model call).
- The fixed system prompt (~1k tokens) is cached (minimum for these models is 512 tokens).
- Every call logs one JSON line on stderr: `{"event":"llm_usage","task":...,"input_tokens":...,"cache_read_input_tokens":...}`.
  `docker compose logs concierge | grep llm_usage` gives the real numbers.
- `POST /snapshots` builds the daily client snapshots (`tools/snapshot.py`); n8n calls it after the 03:00 sync (workflow 5).

## Client commands
`REPORT` (yesterday's recap now) · `STOP` (no more daily recaps; questions still answered) · `START` (resume recaps).

## Channel choice and WhatsApp rules
- **Recommended for clients: the official WhatsApp Cloud API** (Evolution integration `WHATSAPP-BUSINESS`). A non-official number that
  gets banned would cut off every client at once. With the official API, a message sent **more than 24h after the client's last message**
  must be an approved **template**. So the 08:00 recap goes out as a short utility template ("Your daily Astoundz recap for {{1}} is ready.
  Reply REPORT to see it."), and the full recap is sent once the client replies.
- With the non-official connection (Baileys), the recap can be sent directly, but expect a higher ban risk.
- Only message contacts who agreed to receive WhatsApp messages (`client_contacts.opted_in_at`). Honor STOP immediately.

## Local checks
```bash
python3 -m pytest tests/test_concierge.py -q     # logic, guardrails and service flow (no network, no API key)
python3 -m concierge.service                     # prints example facts
```
