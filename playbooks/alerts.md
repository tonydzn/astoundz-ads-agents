# Campaign alerts (WhatsApp via Evolution API + n8n)

**Status:** approved (Nov 2026). Machine-readable catalog: `config/alerts-catalog.json`. Setup: `evolution/README.md`. Workflows: `n8n/README.md` (9, 10, 11).

## Approved decisions
| # | Decision |
|---|---|
| D1 | **Non-official WhatsApp Web connection (Baileys)** through Evolution API |
| D2 | Dedicated SIM/number for alerts only |
| D3 | **Alerts written in English** |
| D4 | **Alerts go only to the client's account manager** (WhatsApp DM). No team group, no escalation to another person *(changed Nov 2026)* |
| D5 | Approvals over WhatsApp allowed for the approval queue only (budget, pauses, adjustments). Never launches, targeting or page publishing |
| D6 | **At 100% of the monthly cap, the client's campaigns are paused automatically** and AL-02 (P1) is sent |
| D7 | **No quiet hours: P1 and P2 are delivered 24 hours a day, 7 days a week** *(changed Nov 2026)* |
| D8 | Clients don't receive WhatsApp messages for now (re-evaluate after 1 month) |
| D9 | Thresholds below approved as starting values; review after 4 weeks |
| + | **Every alert is logged in Supabase and shown in the client portal** (except internal-only operational alerts) |

## Severity levels
| Level | Meaning | Delivery | Recipient | Repeat |
|---|---|---|---|---|
| **P1 Critical** | Money being lost now, account stopped, or leads being lost | Immediately, 24/7 | Account manager (DM) | Reminder every 30 min until OK; after 30 min without OK, also by email to the same manager |
| **P2 High** | Serious; needs action today | Immediately, 24/7 | Account manager (DM) | Reminder after 4h without OK |
| **P3 Medium** | Needs attention, not urgent | Daily digest 08:00 (Central) | Account manager (DM) | Shows again in the next digest if still open |
| **P4 Info** | Summaries, actions taken, opportunities | Weekly digest, Monday 08:00 (Central) | Account manager (DM) | — |

Each account manager receives **only the alerts of the clients they manage** (`alert_recipients.client_id`). A manager who
covers several clients gets one message per alert, with the client's name on line 2. Every client must have exactly one
active account manager recipient; n8n raises AL-23 (internal, by email) if a client has none.

Noise target: **5 or fewer P1/P2 alerts per day** across the agency in normal operation.

## Catalog (default thresholds; per-client overrides in `context.md` → `alerts`)
Spend, cap, account, billing, approval, delivery and tracking alerts are checked **every hour** by the intraday guard
(n8n workflow 14 + `tools/intraday_guard.py`, no AI). At 100% of the monthly cap it pauses every campaign of the client.
| Code | Alert | Trigger | Level | Source | Portal |
|---|---|---|---|---|---|
| AL-01 | Monthly cap at 90% | MTD spend ≥ 90% of cap | P2 | Intraday guard (hourly) + A10 | ✓ |
| AL-02 | Monthly cap reached | MTD spend ≥ 100% of cap (or forecast to reach it today) → **auto-pause** | P1 | Intraday guard (hourly) + A10 + optimizers | ✓ |
| AL-03 | Abnormal daily spend | Today > 150% of the daily budget or > 2× the 7-day average | P1 | Intraday guard (hourly) + A8/A9/A14 | ✓ |
| AL-04 | Forecast off plan | Outside ±25% (P2) / ±10% (P3) | P2/P3 | A10 | ✓ |
| AL-05 | Zero conversions in 24h | 0 conversions while the 7-day average is ≥ 3/day | P1 | A7 | ✓ |
| AL-06 | Conversions dropped sharply | > 50% below the 7-day average | P2 | A7/A10 | ✓ |
| AL-07 | Tracking down | Pixel/CAPI/Events API/server GTM failing | P1 | Intraday guard (hourly) + A7 | ✓ |
| AL-08 | Low event match quality | Meta EMQ < 6 | P3 | A7 | ✓ |
| AL-09 | Account suspended/under review | Disabled, restricted, or verification pending | P1 | Intraday guard (hourly) + A8/A9/A14 | ✓ |
| AL-10 | Billing problem | Payment declined, low balance, spending limit near | P1 | Intraday guard (hourly) + A8/A9/A14 | ✓ |
| AL-11 | Ads disapproved | ≥ 1 disapproved (P2); campaign with no active ads (P1) | P1/P2 | Intraday guard (hourly) + A8/A9/A14 | ✓ |
| AL-12 | Campaign not delivering | 0 impressions for 6h inside its schedule | P2 | Intraday guard (hourly) + A8/A9/A14 | ✓ |
| AL-13 | CPA far above target | > 2× target for 2 days (with minimum volume) | P2 | A8/A9/A14 | ✓ |
| AL-14 | ROAS far below target | < 50% of target for 3 days | P2 | A8/A9/A14 | ✓ |
| AL-15 | CTR / conversion rate drop | > 30% below the 7-day average | P3 | A10 | ✓ |
| AL-16 | Creative fatigue | Frequency ↑ + CTR ↓ (Meta); retention ↓ (TikTok) | P3 | A9/A14 | ✓ |
| AL-17 | Scaling opportunity | Budget-limited with CPA below target | P4 | A8/A10 | ✓ |
| AL-18 | Lead did not reach the CRM | Workflow 1 failed, or lead missing after 5 min | P1 | A11 | ✓ |
| AL-19 | Slow speed to lead | Median first contact > 15 min today | P2 | A11 | ✓ |
| AL-20 | Low lead quality | Qualified rate below threshold for 7 days | P3 | A11 | ✓ |
| AL-21 | Landing page down | Non-200 on 2 checks 5 min apart | P1 | Site monitor | ✓ |
| AL-22 | Landing page too slow | PageSpeed mobile < 50 | P3 | A17 | ✓ |
| AL-23 | n8n workflow failed | Any error (P1 for leads or the router) | P1/P2 | n8n | internal |
| AL-24 | Action blocked by QA | A12 blocked a launch/change | P2 | A12 | internal |
| AL-25 | Approval pending | Unanswered > 4h | P2 | A0 | internal |
| AL-00 | Test alert | `/test-alert` | P3 | any | internal |
| AL-26 | Client needs the account manager | The client assistant (A20) handed off a request or couldn't answer safely | P2 | A20 | internal |
| AL-27 | Unknown number contacted the client assistant | Number not in `client_contacts` | P3 | A20 | internal |
| AL-28 | Daily data not ready | By 04:30 CT the daily snapshot is missing for an active client (sync or build failed) | P2 | snapshot check (workflow 11) | internal |

## How agents raise an alert
```bash
python3 tools/send_alert.py --code AL-13 --client acme --platform google \
  --campaign ACME_GOOG_SEARCH_ROOFING_HOUSTON --metric cpa --value 192 --threshold "target 80" \
  --evidence "2 days, spend 768, 4 conversions" --action-taken "3 negatives added" \
  --suggested-action "Review the tCPA target" --source-agent google-ads-optimizer
```
Rules: one alert per problem; include the evidence with the comparison; say what was already done and what's suggested;
**no lead PII, passwords or tokenized links**. The tool rejects unknown codes, invalid severities and email addresses.

## Message format (English)
```
🔴 [P1 CRITICAL] #A7K2P
ACME Roofing · Meta Ads
Zero conversions in the last 24h
7-day avg: 11/day · Pixel silent for 26h; CAPI OK
Suggested: check the pixel on /thank-you (changed yesterday?)
Reply: OK A7K2P
Portal: https://portal.../acme/alerts/A7K2P
```
- Line 1: level + short code (5 characters, no 0/O/1/I). Line 2: client · platform. Then the problem in one sentence, the numbers with their comparison, what was done, what's suggested. Max 12 lines.
- Emoji by level: 🔴 P1 · 🟠 P2 · 🔵 P3 · 🟢 P4 · ✅ Resolved.

## WhatsApp commands (workflow 10)
| Command | Effect | Who |
|---|---|---|
| `OK <code>` | Acknowledge (stops reminders) | The client's account manager |
| `RESOLVED <code>` | Close manually | The client's account manager |
| `APPROVE <code>` | Approve a pending request in the approval queue | The client's account manager |
| `REJECT <code> [reason]` | Reject a pending request | The client's account manager |
| `STATUS <client>` | MTD spend, forecast, CPA vs. target, open alerts | The client's account manager |
| `MUTE <client> <hours>` | Mute P2/P3 for that client (max 24h; P1 still delivered) | Account manager |
| `HELP` | List commands | Any account manager |

Security: only account managers registered in `alert_recipients` are accepted, and only for their own clients; other numbers are ignored and logged. Approval codes
expire after 24h. Every command is recorded in `alert_events` / `approvals`.

## Noise rules
- **Dedupe:** same `dedupe_key` (code + client + platform + campaign) isn't re-sent within 6h; the occurrence counter goes up instead.
- **Grouping:** multiple P2 alerts for one client within 10 minutes → a single message.
- **No quiet hours:** P1 and P2 are delivered immediately at any hour, including nights and weekends. P3/P4 only in the digests.
- **Rate limit:** at most 10 messages per hour to the same manager; beyond that, one summary message.
- **Auto-resolve:** when the metric returns to normal, send "✅ Resolved" and close the alert.
- **Monthly review (A12):** alerts by type, false alarms, time to acknowledge; propose threshold changes.

## Client portal
Every alert is stored in Supabase `alerts` with its status history in `alert_events`. Portal users see their own client's
alerts where `client_visible = true` (RLS policy `portal_read_alerts`): title, severity, when it happened, what we did, and when it was resolved.
Operational alerts (AL-00, AL-23, AL-24, AL-25) stay internal.

## Success metrics
P1 detection → message < 15 min · time to OK on P1 < 30 min (any hour) · ≤ 5 P1/P2 per day · false alarms < 10% · missed alerts = 0.
