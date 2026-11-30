---
name: tiktok-review
description: Structured TikTok Ads account review for one client - delivery check first, then account, creative and hooks, audience, delivery and placements (TikTok vs. Pangle), conversions, testing and reporting blocks, writing evidence.json before review.md, with findings scored and assigned. Read-only.
---

# TikTok review

Client: $ARGUMENTS (one client per run; ask if missing). Run by **A14 `tiktok-ads-optimizer`**. Read-only.

Follow the shared core first: `playbooks/account-review.md`.
Files: `clients/<slug>/reviews/YYYY-MM-DD-tiktok-evidence.json` and `...-tiktok-review.md`.
Data: the TikTok connector available in the session (Adspirer; load the `adspirer-tiktok-ads` skill first) with
`tiktok_advertiser_id` from `context.md`. If no connector is connected, ask the manager for a TikTok Ads Manager export
(campaign, ad group and ad level, daily, with placement and video metrics) and analyze that; say which source was used.
API money is in **currency units** (not cents, not micros).

## 0. Delivery check
Account status and balance/payment, campaign and ad group status (including "not delivering" reasons: budget, balance,
rejected ads, audience too small), weekly spend for 8 weeks.

## 1. account/
- **Change reviewer:** TikTok has no complete change log through most connectors. Use ad group / ad `modify_time` (or "last edited")
  plus the agency action log (`clients/<slug>/action-log/`). Say in `skipped` that changes may be incomplete.
- **Trend:** weekly cost, conversions, CPA per campaign.

## 2. creative/ (TikTok's main lever)
- **Retention:** 2-second and 6-second view rates, average watch time, completion rate per video vs. the account median → weak hooks.
- **Fatigue:** CTR ↓ and CPA ↑ over 3–5 days; ads older than 14 days without a refresh.
- Tags `hook`, `angle`, `proof`, `format` per video; Spark vs. non-Spark; creator vs. brand content.

## 3. audience/
Targeting (automatic vs. custom), overlap between ad groups, exclusions (`standing_exclusions`, existing customers), audience size warnings.

## 4. delivery and placements/
- **Placements (required):** spend, CTR, clicks, landing page views (or page browse events) and conversions for **TikTok vs. Pangle**
  (and other apps when "automatic placement" is on). Pangle with high CTR and few page views = low-quality inventory.
- **Learning:** ad groups in learning / learning limited; edits that reset learning; budget steps above 20%.
- CPA decomposition (CPM × 1/CTR × 1/CVR); frequency.

## 5. conversions/
Pixel / Events API status and deduplication (A7), optimization event vs. KPI, lag, results vs. page views, check against real leads
(A11). TikTok instant forms: lead quality is often lower — compare qualified rate with Meta for the same client.

## 6. testing/
Split tests and bandits (`tools/bandit.py`) — one variable each; hooks never tested.

## 7. reporting/
Per the shared core. Add one cross-channel line when the client also runs Meta: CPA and qualified-lead rate vs. Meta (→ A2 if it consistently wins or loses).
