# UTM and event standard (M4)

## UTM parameters (all paid links)

| Parameter | Value |
|---|---|
| `utm_source` | `google`, `facebook`, `instagram`, `tiktok` (Meta: use `{{site_source_name}}`) |
| `utm_medium` | `cpc` (search), `paid_social` (Meta/TikTok), `display`, `video` |
| `utm_campaign` | Campaign name in lowercase (e.g. `acme_goog_search_roofing_houston`) |
| `utm_content` | Ad name/ID (Meta: `{{ad.name}}`; Google: `{creative}`; TikTok: `__CID_NAME__`) |
| `utm_term` | Keyword (Google: `{keyword}`) or ad set (Meta: `{{adset.name}}`) |

**Google:** use account-level auto-tagging (gclid) **plus** a tracking template:
`{lpurl}?utm_source=google&utm_medium=cpc&utm_campaign={_campaign}&utm_content={creative}&utm_term={keyword}`
(set the `{_campaign}` custom parameter at campaign level).

**Meta:** URL parameters field:
`utm_source={{site_source_name}}&utm_medium=paid_social&utm_campaign={{campaign.name}}&utm_content={{ad.name}}&utm_term={{adset.name}}`

**TikTok:** URL parameters:
`utm_source=tiktok&utm_medium=paid_social&utm_campaign=__CAMPAIGN_NAME__&utm_content=__CID_NAME__&utm_term=__AID_NAME__`

Click IDs (`gclid`, `fbclid`, `ttclid`) are captured by hidden form fields and stored in the CRM, then used for offline conversions.

## Standard events

| Business action | GA4 | Google Ads | Meta | TikTok |
|---|---|---|---|---|
| Lead form submitted | `generate_lead` | Lead (primary) | `Lead` | `SubmitForm` |
| Phone call (≥60s) | `phone_call` | Calls from ads / website calls | `Contact` | `Contact` |
| Booking / appointment | `book_appointment` | Book appointment | `Schedule` | `Schedule` (custom) |
| Purchase | `purchase` | Purchase (with value) | `Purchase` | `CompletePayment` |
| Qualified lead (CRM) | — | Offline: Qualified lead | Offline/CAPI: `QualifiedLead` (custom) | Offline: custom |
| Closed won (CRM) | — | Offline: Closed won (with value) | Offline/CAPI: `Purchase` | Offline: `CompletePayment` |

- Every browser event and its server event share an **`event_id`** for deduplication.
- Values are in USD, with the `currency` parameter set.
- Only one or two **primary** conversion actions per Google account (what bidding optimizes for). Everything else is secondary.
