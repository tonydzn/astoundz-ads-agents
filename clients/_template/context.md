---
client_name: "Client Name"
client_code: "CODE"            # used in campaign names, 3-8 letters
slug: "client-name"
website: "https://"
industry: ""                   # e.g. home services, legal, ecommerce, B2B SaaS, real estate
special_ad_category: none      # none | housing | employment | credit | social_issues
regulated_vertical: false      # legal, health, finance, real estate, etc.
language: en-US
timezone: America/Chicago
currency: USD                  # account currency. Fields named *_usd hold values in this currency until the system is multi-currency

accounts:
  google_ads_customer_id: ""   # digits only
  meta_ad_account_id: ""       # act_...
  meta_page_id: ""
  meta_pixel_id: ""
  tiktok_advertiser_id: ""
  tiktok_pixel_id: ""
  ga4_property_id: ""
  crm: ""                      # HubSpot, GoHighLevel, Salesforce, ...

goals:
  primary_kpi: cpa             # cpa | roas | leads | revenue
  target_cpa_usd: null
  target_roas: null
  monthly_lead_goal: null
  conversion_lag_days: 3       # days until most conversions are reported (CRM/offline can be longer). Agents don't judge CPA on these days alone
  standing_exclusions: []      # audiences always excluded from prospecting, e.g. [current_customers, converters_180d, employees]

limits:
  monthly_cap_usd: 0           # HARD cap across all platforms. Agents cannot exceed it.
  max_auto_daily_change_pct: 20
  platform_split_usd:          # current approved plan
    google: 0
    meta: 0
    tiktok: 0
  pause_threshold_cpa_multiple: 2
  pause_threshold_min_clicks: 100

alerts:                        # overrides for playbooks/alerts.md defaults (leave empty to use defaults)
  account_manager: ""          # name only; phone numbers live in Supabase alert_recipients
  cap_warning_pct: 90          # AL-01
  min_daily_conversions_for_zero_alert: 3   # AL-05
  cpa_alert_multiple: 2        # AL-13
  speed_to_lead_minutes: 15    # AL-19
  qualified_rate_min_pct: null # AL-20
  client_whatsapp_messages: false   # alerts are never sent to clients (D8); see concierge below

concierge:                     # A20 WhatsApp client assistant (contacts live in Supabase client_contacts)
  mode: off                    # off | shadow (drafts to the manager) | live (replies to the client). Start with shadow for 2 weeks
  daily_recap: true
  topics_to_avoid: []          # e.g. pricing of other services, a sensitive campaign

tracking_status:               # maintained by A7: green | yellow | red
  google: unknown
  meta: unknown
  tiktok: unknown
  server_side: false
  offline_conversions: false
---

# {{client_name}} — Client context

## Business
- What they sell, to whom, and where:
- Main offers and pricing:
- Margins / average order value / customer lifetime value:
- Seasonality:
- Service area (zip codes, cities, radius):

## Ideal customer
- Who they are, what they need, what triggers the purchase:
- Objections:
- Lead qualification rules (what makes a lead qualified):

## Brand voice
- Tone (3 adjectives):
- Words and claims to use:
- Words and claims to **avoid**:
- Proof points (reviews, years in business, certifications, numbers):

## Competitors
| Competitor | Website | Notes |
|---|---|---|

## Constraints
- Legal or policy constraints:
- Approvals needed on the client's side (who approves creative and landing pages):

## History and decisions
| Date | Decision | Why |
|---|---|---|
