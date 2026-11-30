---
name: meta-review
description: Structured Meta Ads (Facebook/Instagram) account review for one client - delivery check first, then account, creative, audience, delivery, conversions, testing and reporting blocks, writing evidence.json before review.md, with every finding linked to evidence, scored and assigned to an owner. Read-only.
---

# Meta review

Client: $ARGUMENTS (one client per run; ask if missing). Run by **A9 `meta-ads-optimizer`**. Read-only.

Follow the shared core first: `playbooks/account-review.md` (step 0 delivery check, window, units, scoring, report format).
Files: `clients/<slug>/reviews/YYYY-MM-DD-meta-evidence.json` and `...-meta-review.md`.

## 0. Load context and check delivery
- `card.md` + `python3 tools/snapshot.py show --client <slug>`; `context.md` for targets, `currency`, `conversion_lag_days`,
  `standing_exclusions`. Meta Ads connector for the rest, with `tools/query_cache.py`.
- `ads_get_ad_accounts` (currency, status, payment method) and `ads_get_ad_entities` level=ad with `delivery` +
  `effective_status`: substatuses such as `account_spend_limit_reached` explain "active but not spending". `ads_get_errors` for hard blocks.
- Weekly spend for 8 weeks: campaign level, `time_increment: "7"`.

## 1. account/
- **Target keeper:** targets used → `evidence.json` → `targets`.
- **Change reviewer:** `ads_account_get_activity_logs` (window + 7 days). Meta's automatic changes (e.g. auto audiences) are listed but are not causes by themselves.
- **Trend:** `ads_insights_performance_trend` (often empty on small accounts; then use weekly spend from step 0).

## 2. creative/
For ads covering ~80% of spend: tags `hook`, `angle`, `proof`, `format`; fatigue (frequency ↑, CTR ↓, CPA ↑ vs. the ad's first 7 days);
claims without proof or against policy. `ads_get_creatives` with the ads' `creative_id` for copy.

## 3. audience/
Overlap between ad sets (same sources, interests + geo) · `standing_exclusions` applied on prospecting · reach vs. audience size.

## 4. delivery/
- **Placements (required):** ad set breakdown `publisher_platform` + `platform_position` with spend, `link_click`, `landing_page_view`,
  results, CTR. Audience Network with high CTR and few landing page views = low-quality clicks.
- CPA decomposition, frequency (prospecting 7-day > 3), learning (`learning_stage_info`).

## 5. conversions/
Lag · optimization event matches the KPI · values when ROAS is a target · `ads_get_dataset_quality` (needs `meta_pixel_id`) ·
results vs. landing page views · check against real contacts (A11).

## 6. testing/
Running tests (`ads_experiment_list_tests`, Supabase `experiments`): one variable each? Paused ad sets whose creatives never delivered.

## 7. reporting/
Evidence linker → priority scorer → owner assigner → summary writer, per the shared core.
