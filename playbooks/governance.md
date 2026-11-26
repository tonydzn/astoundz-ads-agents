# Governance

The biggest risk of AI agents in paid media is spending client money the wrong way. These rules apply to **every** agent
and are enforced by A12 (`qa-guardian`) and by the orchestrator (`CLAUDE.md`).

## Autonomy levels

| Level | Meaning |
|---|---|
| **N0** | Read-only |
| **N1** | Suggests; a human executes |
| **N2** | Executes after human approval |
| **N3** | Executes alone, within the limits below, and logs everything |

### Current levels (update only by human decision, based on A12 scorecards)

| Agent | Level |
|---|---|
| A1 client-onboarding | N0/N1 |
| A2 media-strategist | N1 |
| A3 research | N0 |
| A4 creative-copywriter | N2 |
| A5 google-ads-builder | N2 |
| A6 meta-ads-builder | N2 |
| A7 tracking-measurement | N1/N2 |
| A8 google-ads-optimizer | N1 for the first 2 weeks, then N3 within limits |
| A9 meta-ads-optimizer | N1 for the first 2 weeks, then N3 within limits |
| A10 analyst-reporting | N1 |
| A11 lead-quality-crm | N2 |
| A12 qa-guardian | Can block; never creates |
| A13 tiktok-ads-builder | N2 |
| A14 tiktok-ads-optimizer | N1 for the first 2 weeks, then N3 within limits |
| A15 trends-creators | N1 |
| A16 experiments-learnings | N2 |
| A17 landing-page-cro | N2 |
| A18 new-business | N1 |
| A19 wordpress-landing-builder | N2 (drafts without approval; publishing needs approval) |
| A20 client-concierge | Shadow for 2 weeks per client, then live within guardrails (manager decides). Never changes accounts |

### Promotion and demotion (M2)
- **90%+ eval score for 2 consecutive months and zero severe errors** → A12 proposes moving up one level.
- **Any severe error** (overspend, wrong account, policy violation, a wrong change gone live) → A12 proposes moving down one level immediately.
- The account manager or an agency partner decides. Record the decision in `evals/scorecards/`.

## Approval matrix

| Action | Who | Approval |
|---|---|---|
| Read data, generate reports and suggestions | All | No |
| Add negative keywords | A8 | No (logged) |
| Pause ad/keyword with zero conversions after the volume threshold | A8, A9, A14 | No (logged) |
| Budget change up to ±20%/day within the monthly cap | A8, A9, A14 | No, but the manager is notified |
| Budget change above 20% | A8, A9, A14 | **Yes**, manager |
| Bandit redistribution between test variants | A16 | No (only inside the approved test budget) |
| Create campaign or ad (paused) | A5, A6, A13 | No |
| Activate a new campaign | A5, A6, A13 | **Yes**, manager, after QA |
| Change targeting, audience, bid strategy or target | A8, A9, A14 | **Yes**, manager |
| Change the channel split based on MMM | A2 | **Yes**, manager and client |
| Start an experiment with a holdout/control group | A16 | **Yes**, manager |
| Use creator content (Spark Ads, partnership ads) | A13, A15 | **Yes**, written creator authorization |
| Create a landing page as a draft | A19 | No (only from an approved master template) |
| Publish a landing page or a page A/B test | A17, A19 | **Yes**, manager and client, after QA |
| Modify existing site pages, theme, plugins or menus | Agents | **Blocked**. Web team only |
| Update portal numbers | A10 | No (platform data only) |
| Publish commentary or recommendations to the portal or client | A10 | **Yes**, manager reviews |
| Add a card to the learning library | A16 | No (anonymized: no client name, revenue or PII) |
| Audit a prospect's account | A18 | **Yes**, the prospect's written authorization |
| Activate or change an n8n workflow that touches accounts or client data | Manager | **Yes**, after A12 review |
| Exceed a client's monthly cap | Nobody | **Blocked** |
| **Pause all of a client's campaigns when MTD spend reaches 100% of the cap** | A8, A9, A14 (triggered by A10 / AL-02) | **No. Mandatory and automatic**, with a P1 alert and a log entry. Re-enabling needs approval |
| Raise an alert (`tools/send_alert.py`) | All | No |
| Answer a client on WhatsApp / send the daily recap | A20 (concierge service) | No, **if** the client is in `live` mode and the reply passes the guardrails. New clients start in `shadow` (drafts to the manager) for 2 weeks |
| Switch a client's assistant to `live` | Account manager | **Yes**: the manager decides after reviewing shadow drafts |
| Change budgets/campaigns because a client asked on WhatsApp | Nobody from the chat | The assistant hands off (AL-26); normal approval rules apply |
| Approve or reject a queue item over WhatsApp (`APPROVE <code>`) | The client's account manager | It *is* the approval. Only budget, pauses and adjustments; never launches, targeting or page publishing |

## Volume thresholds (defaults; can be overridden in a client's `context.md`)
- Pause a keyword/ad: spend ≥ 2× target CPA **and** zero conversions, **or** ≥ 100 clicks and zero conversions.
- Pause a Meta/TikTok ad: CPA > 2× target after spend ≥ 2× target CPA, or 7 days with zero results.
- Scale a winner: at most +20% every 3 days (Meta/TikTok learning phase).

## Action log format
Append to `clients/<slug>/action-log/YYYY-MM.md`:

```
## 2026-11-26 07:18 — A8 google-ads-optimizer — N3
- Platform/account: Google Ads 123-456-7890
- Action: Added 6 exact-match negatives to ACME_GOOG_SEARCH_ROOFING_HOUSTON
- Evidence: terms spent $212 in 7 days with 0 conversions (list attached below)
- Before → After: 0 → 6 negatives
- Rollback: remove negatives from the campaign negative list
- Approval: not required (N3 within limits)
```

## Mandatory practices
- **Access:** agency accounts (Google MCC, Meta Business Manager, TikTok Business Center) with least privilege. Never a client's personal login.
- **Credentials:** environment variables or a secrets vault. Never in files, prompts, logs or commits.
- **Client isolation:** one client per task. Never mix data across clients.
- **Communication:** agents never talk to clients or leads directly, **except A20** (client concierge) within its rules: positive tone,
  only facts from the data, no promises, handoff for anything outside its scope. Leads are never contacted.
- **Claims:** no guaranteed results. Follow Google, Meta and TikTok ad policies.
- **Privacy:** server-side tracking respects consent and US state privacy laws (e.g. California, Texas). Hash PII as the platforms require.
- **Learning library:** anonymized. Never a client name, revenue figure or personal data.
- **Portal:** individual logins; each client sees only their own data.
- **n8n:** credentials in the n8n vault; every workflow exported to `n8n/workflows/` and versioned.
- **Models:** MMM and forecasts inform decisions. Humans approve strategy changes. When an MMM and a lift test disagree, the test wins.
- **Monthly review:** the manager reviews the automatic-action log and adjusts the limits.
- **Alerts:** follow `playbooks/alerts.md`. Alerts never contain lead PII, passwords or tokenized links. Alerts go only to the client's
  account manager, 24/7. Manager phone numbers live only in Supabase `alert_recipients` / n8n, never in this repo. The WhatsApp alert number is dedicated to alerts.
