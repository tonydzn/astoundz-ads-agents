---
name: google-review
description: Structured Google Ads account review for one client - delivery check first, then account, search terms and keywords, creative, delivery and networks, conversions, testing and reporting blocks, writing evidence.json before review.md, with findings scored and assigned. Read-only (GAQL via google-ads-mcp).
---

# Google review

Client: $ARGUMENTS (one client per run; ask if missing). Run by **A8 `google-ads-optimizer`**. Read-only.

Follow the shared core first: `playbooks/account-review.md`.
Files: `clients/<slug>/reviews/YYYY-MM-DD-google-evidence.json` and `...-google-review.md`.
Data: `google-ads-mcp` → `search_search` (GAQL) with `customer_id` = `google_ads_customer_id` from `context.md`.
Costs are **micros** (÷ 1,000,000). Use `metadata_get_resource_metadata` if a field is rejected. If the server is not connected, say so and stop.

## 0. Delivery check
```sql
SELECT customer.currency_code, customer.status FROM customer
SELECT campaign.name, campaign.status, campaign.primary_status, campaign.primary_status_reasons,
       campaign.advertising_channel_type, campaign_budget.amount_micros, metrics.cost_micros
FROM campaign WHERE campaign.status = 'ENABLED' AND segments.date DURING LAST_30_DAYS
SELECT segments.week, metrics.cost_micros, metrics.conversions FROM customer
WHERE segments.date BETWEEN '<8 weeks ago>' AND '<yesterday>'
```
`primary_status_reasons` explains enabled-but-not-serving (budget, billing, policy, ads in review, bidding learning).
Billing/account limits that the API doesn't expose → ask the manager and list in `skipped`.

## 1. account/
- **Change reviewer** (`change_event`, last 30 days max; needs a date filter and LIMIT):
  ```sql
  SELECT change_event.change_date_time, change_event.change_resource_type, change_event.resource_change_operation,
         change_event.changed_fields, change_event.user_email, change_event.client_type, campaign.name
  FROM change_event
  WHERE change_event.change_date_time >= '<YYYY-MM-DD 14+7 days ago>' AND change_event.change_date_time <= '<today>'
  ORDER BY change_event.change_date_time DESC LIMIT 200
  ```
  Store the author as a role (team member / Google automated), never the email.
- **Trend:** weekly cost, conversions, CPA/ROAS per campaign.

## 2. search terms and keywords/ (Google's "audience" block)
- **Search terms:** `search_term_view` last 14–30 days, by cost: terms with spend > 2× target CPA and 0 conversions → negatives (check they
  don't block converting terms); converting terms not yet keywords → new keywords (N2).
- **Keywords:** Quality Score < 5 (`ad_group_criterion.quality_info.*`), keywords with spend and no conversions after 100+ clicks.
- **Overlap:** the same search term served by several ad groups/campaigns (cannibalization) → negatives or restructure (N2).

## 3. creative/
RSAs: `ad_group_ad.ad_strength`, `ad_group_ad.policy_summary.approval_status`; asset performance labels (`ad_group_ad_asset_view`);
tag headlines by `angle` / `proof` per the learning card values. PMax: asset group strength.

## 4. delivery and networks/
- **Networks (required):** `segments.ad_network_type` per campaign (SEARCH, SEARCH_PARTNERS, CONTENT, YOUTUBE...) with cost, clicks,
  conversions. Search Partners or Display with spend and no conversions = low-quality inventory (same idea as Meta Audience Network).
- **Impression share:** `metrics.search_impression_share`, `search_budget_lost_impression_share`, `search_rank_lost_impression_share`
  on profitable campaigns (budget loss on a winner = scaling opportunity, AL-17).
- **Learning:** `campaign.bidding_strategy_system_status` (LEARNING_*, LIMITED_*); bid target changes in step 1.
- CPA decomposition with **CPC** instead of CPM: CPC × 1/CVR (CTR explains rank/QS).
- Geo: `user_location_view` / `geographic_view` spend outside the service area.

## 5. conversions/
`conversion_action` (status, primary_for_goal, category, counting type, attribution model) and `metrics.conversions_by_conversion_date`
vs. `metrics.conversions` for lag. Primary conversions should match the plan's KPI (no page views or clicks as primary).
Enhanced Conversions / offline import status → A7. Compare with real leads in the CRM (A11).

## 6. testing/
`experiment` resources and Supabase `experiments`: one variable each, sample reached?

## 7. reporting/
Per the shared core.
