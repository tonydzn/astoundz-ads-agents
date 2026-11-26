# Campaign alerts (WhatsApp via Evolution API + n8n)

**Status:** approved (Nov 2026). Machine-readable catalog: `config/alerts-catalog.json`. Setup: `evolution/README.md`. Workflows: `n8n/README.md` (9, 10, 11).

## Approved decisions
| # | Decision |
|---|---|
| D1 | **Non-official WhatsApp Web connection (Baileys)** through Evolution API |
| D2 | Dedicated SIM/number for alerts only |
| D3 | **Alerts written in English** |
| D4 | P1 goes to the account manager + the team group; escalation to an agency partner after 30 minutes without OK |
| D5 | Approvals over WhatsApp allowed for the approval queue only (budget, pauses, adjustments). Never launches, targeting or page publishing |
| D6 | **At 100% of the monthly cap, the client's campaigns are paused automatically** and AL-02 (P1) is sent |
| D7 | Quiet hours 21:00–07:00 America/Chicago: only P1 is delivered |
| D8 | Clients don't receive WhatsApp messages for now (re-evaluate after 1 month) |
| D9 | Thresholds below approved as starting values; review after 4 weeks |
| + | **Every alert is logged in Supabase and shown in the client portal** (except internal-only operational alerts) |

## Severity levels
| Level | Meaning | Delivery | Recipients | Repeat / escalation |
|---|---|---|---|---|
| **P1 Critical** | Money being lost now, account stopped, or leads being lost | Immediately, 24/7 | Team group + account manager (DM) | No OK in 30 min → escalation contact; reminder every 2h until resolved; email fallback |
| **P2 High** | Serious; needs action today | Immediately 07:00–21:00; otherwise queued to 07:00 | Team group | Reminder after 4h without OK |
| **P3 Medium** | Needs attention, not urgent | Daily digest 08:00 | Team group | Shows again in the next digest if still open |
| **P4 Info** | Summaries, actions taken, opportunities | Weekly digest, Monday 08:00 | Team group | — |

Noise target: **5 or fewer P1/P2 alerts per day** across the agency in normal operation.

## Catalog (default thresholds; per-client overrides in `context.md` → `alerts`)
| Code | Alert | Trigger | Level | Source | Portal |
|---|---|---|---|---|---|
| AL-01 | Monthly cap at 90% | MTD spend ≥ 90% of cap | P2 | A10 | ✓ |
| AL-02 | Monthly cap reached | MTD spend ≥ 100% of cap (or forecast to reach it today) → **auto-pause** | P1 | A10 + optimizers | ✓ |
| AL-03 | Abnormal daily spend | Today > 150% of the daily budget or > 2× the 7-day average | P1 | A8/A9/A14 | ✓ |
| AL-04 | Forecast off plan | Outside ±25% (P2) / ±10% (P3) | P2/P3 | A10 | ✓ |
| AL-05 | Zero conversions in 24h | 0 conversions while the 7-day average is ≥ 3/day | P1 | A7 | ✓ |
| AL-06 | Conversions dropped sharply | > 50% below the 7-day average | P2 | A7/A10 | ✓ |
| AL-07 | Tracking down | Pixel/CAPI/Events API/server GTM failing | P1 | A7 | ✓ |
| AL-08 | Low event match quality | Meta EMQ < 6 | P3 | A7 | ✓ |
| AL-09 | Account suspended/under review | Disabled, restricted, or verification pending | P1 | A8/A9/A14 | ✓ |
| AL-10 | Billing problem | Payment declined, low balance, spending limit near | P1 | A8/A9/A14 | ✓ |
| AL-11 | Ads disapproved | ≥ 1 disapproved (P2); campaign with no active ads (P1) | P1/P2 | A8/A9/A14 | ✓ |
| AL-12 | Campaign not delivering | 0 impressions for 6h inside its schedule | P2 | A8/A9/A14 | ✓ |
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
| `OK <code>` | Acknowledge (stops escalation) | Team (allow-listed numbers) |
| `RESOLVED <code>` | Close manually | Team |
| `APPROVE <code>` | Approve a pending request in the approval queue | Approvers |
| `REJECT <code> [reason]` | Reject a pending request | Approvers |
| `STATUS <client>` | MTD spend, forecast, CPA vs. target, open alerts | Team |
| `MUTE <client> <hours>` | Mute P2/P3 for that client (max 24h; P1 still delivered) | Account manager |
| `HELP` | List commands | Team |

Security: only allow-listed numbers (in `alert_recipients`) are accepted; others are ignored and logged. Approval codes
expire after 24h. Every command is recorded in `alert_events` / `approvals`.

## Noise rules
- **Dedupe:** same `dedupe_key` (code + client + platform + campaign) isn't re-sent within 6h; the occurrence counter goes up instead.
- **Grouping:** multiple P2 alerts for one client within 10 minutes → a single message.
- **Quiet hours:** 21:00–07:00 Central → P1 only. **Weekends:** P1 normal; P2 at 09:00 and 17:00; P3 in Monday's digest.
- **Rate limit:** at most 10 messages per hour to the group; beyond that, one summary message.
- **Auto-resolve:** when the metric returns to normal, send "✅ Resolved" and close the alert.
- **Monthly review (A12):** alerts by type, false alarms, time to acknowledge; propose threshold changes.

## Client portal
Every alert is stored in Supabase `alerts` with its status history in `alert_events`. Portal users see their own client's
alerts where `client_visible = true` (RLS policy `portal_read_alerts`): title, severity, when it happened, what we did, and when it was resolved.
Operational alerts (AL-00, AL-23, AL-24, AL-25) stay internal.

## Success metrics
P1 detection → message < 15 min · time to OK on P1 < 30 min · ≤ 5 P1/P2 per day · false alarms < 10% · missed alerts = 0.
