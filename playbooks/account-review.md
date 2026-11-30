# Account review — shared core (Meta, Google, TikTok)

Used by `/meta-review`, `/google-review` and `/tiktok-review`. Each skill adds its platform blocks; the rules here are the same
for all three. Read-only: nothing is changed during a review.

## Rule: evidence first, words later
Findings go into `clients/<slug>/reviews/YYYY-MM-DD-<platform>-evidence.json` (schema: `playbooks/evidence-schema.md`).
`review.md` is written only from that file. A sentence without an `evidence_id` behind it is not allowed.

## Step 0 — Is the account delivering? (always first)
Before any comparison, check spend per week for the last 8 weeks and the delivery status of every "active" campaign.
- **Active but zero spend** (spend limit, billing, account restriction, policy, budget exhausted, ads in review) → this is
  finding #1, priority 9, owner = account manager (+ the platform optimizer). Stop the performance blocks from judging
  "current vs. previous" on empty periods; analyze the last period that had delivery instead and say so in `window.note`.
- **Partial delivery** (spend well under budget for 7+ days) → finding in the delivery block.

## Window
Default: last 14 complete days vs. the previous 14. If there are fewer than ~10 conversions in the window, widen to 28 or 90 days
and lower `confidence`. Never judge the last `conversion_lag_days` (from `context.md`, default 3) on CPA alone.

## Money and units
- Report money in the account's currency (`currency` in `context.md`; check it against the platform's account currency).
  Fields named `*_usd` in `context.md` hold values in that currency until the system is made multi-currency.
- Units: Google API = **micros** (÷ 1,000,000) · Meta API budgets = **cents** · TikTok API = currency units.
  State both values when you write a budget ("R$25.00/day = 2500").

## Checks every platform runs
1. **Change check:** the platform's change history for the window + 7 days before it. Every performance shift is checked against it first.
2. **Learning check:** entities in learning / learning-limited, and whether a change reset learning; flag edits that broke "+20% every 3 days".
3. **CPA decomposition** (whenever CPA moved > 15%): CPM (or CPC) × 1/CTR × 1/CVR → name the driver and route it
   (auction/audience → optimizer/A2 · creative → A4 · page → A17 · form/lead quality → A11).
4. **Low-quality inventory:** spend share, CTR and **click → landing page view** by placement/network. Very high CTR with few page
   views is a sign of accidental clicks (Meta Audience Network, Google Search Partners/Display, TikTok Pangle).
5. **Conversion sanity:** results vs. page views (a conversion rate far above the page-view rate means the event fires too early or is
   inflated) and a check against real contacts in the CRM/WhatsApp (A11). Tracking problems → A7.
6. **Testing:** one variable per test; untested creatives or ad groups that never delivered.

## Scoring and report
- `priority = impact × confidence` (1–3 each, see schema). Sort descending. One owner + autonomy level per finding.
- `review.md`: Top 3 first (what, numbers, cause, action, owner) · **Facts** · **What we think is happening** (with how we'll check) ·
  **What we don't know yet** (everything in `skipped`) · next steps in order.
- Write in the client's `language` from `context.md`.
- N2 items go to A12 with the evidence file, then the approval format from CLAUDE.md. N3 items follow the optimizer's rules and the action log.
- If `context.md` lacks targets (CPA/ROAS, cap), say so in `skipped` and list "define targets" as the first next step.
