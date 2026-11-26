# Evolution API setup (WhatsApp alerts)

Approved setup: **non-official WhatsApp Web connection (Baileys)**, on a **dedicated SIM**, sending alerts **only to the
internal team** (the "Astoundz - Alerts" group and the account managers). Alerts are written **in English**.
Clients don't get WhatsApp messages (decision D8). They see their alert log in the client portal instead.

> **Risk:** Baileys isn't an official WhatsApp API, so the number can be banned. Mitigations: a dedicated number (never a
> personal number or the agency's main business number), low volume, recipients who saved the number, no bulk or marketing
> messages, and an email fallback for P1 alerts. If clients ever receive messages, add a second instance on the official
> WhatsApp Cloud API (`integration: WHATSAPP-BUSINESS`).

## 1. Server
Same VPS as n8n. Docker + Docker Compose, and a reverse proxy (Caddy/Nginx/Traefik) with HTTPS for `wa.your-domain.com` → `127.0.0.1:8080`.

```bash
cd evolution
cp .env.example .env          # set AUTHENTICATION_API_KEY, POSTGRES_PASSWORD (in two places), SERVER_URL
docker compose up -d
curl -s https://wa.your-domain.com/   # → "Welcome to the Evolution API, it is working!"
```

## 2. Create the instance and connect the dedicated number
```bash
export EVO=https://wa.your-domain.com KEY=<AUTHENTICATION_API_KEY>

curl -s -X POST "$EVO/instance/create" -H "apikey: $KEY" -H "Content-Type: application/json" \
  -d '{"instanceName":"astoundz-alerts","integration":"WHATSAPP-BAILEYS","qrcode":true}'

# Get the QR code (base64) and scan it with WhatsApp on the dedicated phone: Linked devices → Link a device
curl -s "$EVO/instance/connect/astoundz-alerts" -H "apikey: $KEY"

curl -s "$EVO/instance/connectionState/astoundz-alerts" -H "apikey: $KEY"   # → "state": "open"
```

## 3. Alert group
On the dedicated phone, create the WhatsApp group **"Astoundz - Alerts"** and add the team. Then get its JID:
```bash
curl -s "$EVO/group/fetchAllGroups/astoundz-alerts?getParticipants=false" -H "apikey: $KEY"
# → id like 1203630xxxxxxxx@g.us   → store it in Supabase alert_recipients (kind = 'group')
```
Store people (account managers, the escalation partner) in `alert_recipients` too. **Phone numbers live only in Supabase/n8n, never in this repo.**

## 4. Incoming commands webhook (→ n8n workflow 10)
```bash
curl -s -X POST "$EVO/webhook/set/astoundz-alerts" -H "apikey: $KEY" -H "Content-Type: application/json" -d '{
  "webhook": {
    "enabled": true,
    "url": "https://n8n.your-domain.com/webhook/wa-commands",
    "headers": {"X-Alert-Secret": "<ALERTS_WEBHOOK_SECRET>"},
    "byEvents": false,
    "base64": false,
    "events": ["MESSAGES_UPSERT", "CONNECTION_UPDATE"]
  }
}'
```

## 5. Test a message
```bash
curl -s -X POST "$EVO/message/sendText/astoundz-alerts" -H "apikey: $KEY" -H "Content-Type: application/json" \
  -d '{"number":"<group-jid>@g.us","text":"[TEST] Astoundz alerts are connected."}'
```
Then, from the repo: `/test-alert` (sends `AL-00` through the whole n8n → Evolution → WhatsApp → Supabase chain).

## 6. Operations
- **Store the API key in n8n credentials** (Header Auth: `apikey`), not in workflow JSON.
- **Back up** the Postgres volume daily (it holds the WhatsApp session, so you won't need to re-scan the QR code after a failure).
- **Health:** n8n workflow 11 checks `connectionState` every 5 minutes and emails the manager if it's not `open`.
- **Warm-up:** for the first week, send only the daily digest and tests. Keep volume low afterwards (target: 5 or fewer P1/P2 alerts a day).
- **Updates:** pin `EVOLUTION_IMAGE` to a tested version; test upgrades on a second instance first.
