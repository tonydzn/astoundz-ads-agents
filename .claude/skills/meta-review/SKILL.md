---
name: meta-review
description: Structured Meta Ads (Facebook/Instagram) account review for one client - 7 checklist blocks (account, creative, audience, delivery, conversions, testing, reporting) that first write evidence.json and only then review.md, with every finding linked to evidence, scored by priority and assigned to an owner agent. Read-only; changes go through the normal approval flow.
---

# Meta review

Client: $ARGUMENTS (one client per run; ask if missing). Default window: last 14 days vs. the previous 14 days.

Run by **A9 `meta-ads-optimizer`**. This is **read-only**: nothing is changed in the account during the review.
Every proposed change goes out afterwards in the normal approval format, passing A12 first.

**Rule: evidence first, words later.** Steps 1–6 only add findings to `evidence.json`. Step 7 writes `review.md` *from*
`evidence.json`. A sentence in the review that has no `evidence_id` behind it is not allowed.

Files:
- `clients/<slug>/reviews/YYYY-MM-DD-meta-evidence.json` (schema: `playbooks/evidence-schema.md`)
- `clients/<slug>/reviews/YYYY-MM-DD-meta-review.md`

## 0. Load context (once)
- `clients/<slug>/card.md` + `python3 tools/snapshot.py show --client <slug>`. Use `context.md` for targets
  (`target_cpa_usd` / `target_roas`), `conversion_lag_days`, `standing_exclusions` and the cap.
- Then query the Meta Ads connector only for what the snapshot doesn't have, with `tools/query_cache.py` before and after.

## 1. account/
- **Target keeper:** write the targets used in the review into `evidence.json` → `targets`. Every "good/bad" judgment compares against these.
- **Change reviewer:** `ads_account_get_activity_logs` for the window + 7 days before it. List budget, status, bid, audience,
  creative and optimization-event changes with date and author. **Every performance shift in later blocks must be checked
  against this list first** ("CPA rose on the 12th; budget +40% on the 11th").
- **Trend analyst:** spend, results, CPA/ROAS by week for the window (snapshot first; `ads_insights_performance_trend` if needed).

## 2. creative/
For each ad with meaningful spend (top ads covering ~80% of spend):
- **Tags:** `hook` (first 3 s / first line), `angle` (pain · proof · offer · urgency · identity · authority · ...),
  `proof` (review · number · before/after · logo · none), `format` (image_1x1 · video_9x16 · carousel · ...). Store them in the finding.
- **Fatigue reviewer:** frequency rising + CTR falling + CPA rising vs. the ad's first 7 days.
- **Proof checker:** flag ads whose claim has no proof, and claims that break policy (guarantees, personal attributes).
- Summary: which angles/hooks win in this account → owner A4 (new variants) and A16 (learning card).

## 3. audience/
- **Overlap checker:** ad sets in the same campaign or objective targeting overlapping audiences (same custom/lookalike
  sources, same interests + geo) and competing in the same auction. Propose consolidation (N2).
- **Exclusion reviewer:** confirm `standing_exclusions` from `context.md` are applied (current customers, recent converters,
  employees, out-of-area). Missing exclusion on prospecting = finding.
- **Reach analyst:** reach vs. estimated audience size; small audiences with high frequency.

## 4. delivery/
- **CPA decomposition (required whenever CPA moved more than 15%):** split the change into
  **CPM** (auction cost) × **1/CTR** (creative) × **1/CVR** (landing page / offer / lead form).
  Name the dominant driver and route it: CPM → A2/A9 (auction, audience, seasonality; use
  `ads_insights_auction_ranking_benchmarks`) · CTR → A4 · CVR → A17 (page) or A11 (form / lead quality).
- **Frequency reviewer:** prospecting ad sets with 7-day frequency > 3 (or the client's override).
- **Placement reader:** spend and CPA by placement; placements with spend and no results.
- **Learning checker:** ad sets in "Learning" / "Learning limited", and whether a change in step 1 reset learning.
  Flag edits that broke the "max +20% every 3 days" rule.

## 5. conversions/
- **Lag reviewer:** don't judge the last `conversion_lag_days` (default 3) on CPA alone; mark those days `immature` in the
  evidence and never use them as the only reason to pause.
- **Event mapper:** optimization event per ad set matches the plan's primary KPI.
- **Value checker:** when ROAS is a target, purchase/lead values are sent and plausible.
- **Dedup / funnel reader:** dataset health via `ads_get_dataset_quality` (deduplication, Event Match Quality), and the
  drop-off from click → landing view → lead → qualified (A11 data). Tracking problems → owner A7.

## 6. testing/
- Running tests from Supabase `experiments`: does each one change **one variable only** (variable keeper)? Is it at the planned
  sample size? Read results (`ads_experiment_list_tests`) and propose the next test with a hypothesis → owner A16.

## 7. reporting/ (Review Lead)
1. **Evidence linker:** every finding has `evidence` with source, metric, window and value. Drop findings without it.
2. **Priority scorer:** `priority = impact × confidence` (each 1–3; see schema). Sort descending.
3. **Owner assigner:** one owner agent per finding (A2, A4, A7, A9, A11, A16, A17) and the autonomy level of the fix (N1/N2/N3).
4. **Summary writer:** write `review.md` from `evidence.json`:
   - Top 3 findings first (each: what, evidence numbers, cause, proposed action, owner).
   - Then one short section per block, only with findings that exist.
   - Same three-block style as client reports: **Facts** · **What we think is happening** (with how we'll check) · **What we don't know yet**.
5. Send N2 items to A12 with the evidence file, then present them in the approval format from CLAUDE.md.
   N3 items (pause losers, ±20% budget inside the cap) follow A9's normal rules and are logged in the action log.

Output in chat: the top 3 findings, approvals needed, and the two file paths.
