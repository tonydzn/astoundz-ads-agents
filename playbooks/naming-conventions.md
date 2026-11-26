# Naming conventions

Consistent names make reporting, automation and QA possible. Use UPPERCASE with underscores, no spaces or special characters.

## Campaigns
`CLIENT_PLATFORM_TYPE_THEME_GEO[_EXTRA]`

| Part | Values |
|---|---|
| CLIENT | Short client code, 3–8 letters (e.g. `ACME`) |
| PLATFORM | `GOOG`, `META`, `TIK` |
| TYPE | Google: `SEARCH`, `PMAX`, `DGEN`, `LSA`, `VIDEO`, `DISPLAY` · Meta: `ADVPLUS`, `LEADS`, `SALES`, `TRAFFIC`, `AWARE`, `RTG` · TikTok: `SMART`, `CONV`, `LEADGEN`, `SPARK`, `SHOP` |
| THEME | Service, product or audience (e.g. `ROOFING`, `BRAND`, `COMPETITOR`) |
| GEO | `HOUSTON`, `TX`, `US`, … |
| EXTRA | Optional: `TEST`, `Q1PROMO`, … |

Examples: `ACME_GOOG_SEARCH_ROOFING_HOUSTON` · `ACME_META_LEADS_INSPECTION_TX` · `ACME_TIK_SMART_CONV_PRODUCT_US`

## Ad groups / ad sets
`THEME_AUDIENCE_MATCH` (e.g. `ROOF_REPAIR_EXACT`, `LAL1_PURCHASERS`, `BROAD_25_54`)

## Ads
`ANGLE_FORMAT_VERSION` (e.g. `PROOF_VID9X16_V2`, `OFFER_IMG1X1_V1`, `PAIN_CAROUSEL_V3`)

## Landing pages
Slug: `lp-<service>-<geo>[-<variant>]` (e.g. `lp-roof-repair-houston`, `lp-roof-repair-houston-b`)

## Files
`YYYY-MM-DD-<topic>.md` inside the client folder (e.g. `plans/2026-12-01-media-plan.md`).
