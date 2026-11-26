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
| 1 | Real-time leads | Webhook from Meta/Google/TikTok lead forms and Gravity Forms | Normalize the lead → CRM (with UTMs and click IDs) → notify the client → ask A11 to classify it | A11 | 2 |
| 2 | Scheduled routines | Cron (07:00 daily, Mon weekly, 1st monthly) | Trigger the `/daily-check`, `/weekly-review` and `/monthly-review` runs | A0 | 3 |
| 3 | Alerts | Webhook from agents / threshold checks | Slack, WhatsApp or email to the manager (urgent vs. digest) | A7, A10 | 2 |
| 4 | Approvals | Agent posts an approval request | Message with Approve/Reject buttons → callback → executes or cancels, and logs the decision | A0, A12 | 3 |
| 5 | Data sync | Daily 03:00 | Pull Google/Meta/TikTok/GA4 metrics → Supabase `daily_metrics` | A10, A16 | 2 |
| 6 | Offline conversions | CRM stage change (qualified/won) | Send the conversion (with value and click ID) back to Google, Meta and TikTok | A7, A11 | 3 |
| 7 | Onboarding | Briefing form submitted | Create the client folder/tasks, request accounts access, notify A1 | A1 | 4 |
| 8 | Portal refresh | After workflow 5 | Refresh the portal views and attach the weekly report data | A10 | 4 |

## Conventions
- Export every workflow as JSON into `n8n/workflows/<nn>-<name>.json` and commit it (credentials are not included in exports).
- Every workflow has an error branch that notifies the manager.
- Any workflow that writes to ad accounts or client data needs A12 review and manager approval before activation.
