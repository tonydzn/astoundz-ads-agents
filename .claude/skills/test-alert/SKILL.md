---
name: test-alert
description: Send a test alert (AL-00) through the whole chain - send_alert.py, then n8n workflow 9, then Evolution API, then WhatsApp, then the Supabase log - and report each step's result.
---

# Test alert: $ARGUMENTS (optional client slug; default "astoundz")

1. Dry run: `python3 tools/send_alert.py --code AL-00 --client <slug> --evidence "Pipeline test" --dry-run` and show the payload.
2. Send: `python3 tools/send_alert.py --code AL-00 --client <slug> --evidence "Pipeline test"`.
   - If `ALERTS_WEBHOOK_URL`/`ALERTS_WEBHOOK_SECRET` aren't set, stop and explain how to set them (`.env`).
3. Ask the user to confirm that the message arrived on the WhatsApp of that client's **account manager** (AL-00 is P3, so
   outside a digest it's delivered as a test message by workflow 9).
4. If Supabase is connected, check that a row exists in `alerts` with the returned `alert_id` and `client_visible = false`.
5. Report: ✅/❌ for each step (tool, router HTTP response, WhatsApp delivery, Supabase log) and the next fix if something failed.
