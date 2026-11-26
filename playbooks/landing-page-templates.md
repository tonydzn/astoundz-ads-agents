# Landing page master templates (A17 / A19)

Master templates are Divi pages built **once** by the web team, using the current astoundz.com design, and kept as
**draft or private**. A19 clones them and fills the `{{PLACEHOLDERS}}`. It never builds layouts from scratch.

Fill in the **Page ID** column after creating each template in WordPress.

| # | Template | Page ID | Best for | Sections | Required placeholders |
|---|---|---|---|---|---|
| 1 | Local service | _TBD_ | Google Search, Local Services (law, clinics, home services) | Hero with city, benefits, proof, service area, short form, click-to-call | `TITLE, SUBTITLE, BENEFIT_1..3, PROOF_HEADLINE, CTA_TEXT, PHONE, SERVICE_AREA, HERO_IMAGE_URL` |
| 2 | B2B lead gen | _TBD_ | LinkedIn, Google Search, Meta Leads | Problem → solution, case results, client logos, qualifying form | `TITLE, SUBTITLE, PROBLEM, SOLUTION, RESULT_1..3, CTA_TEXT, HERO_IMAGE_URL` |
| 3 | Offer / promo | _TBD_ | Meta, TikTok | Offer hero, deadline, video testimonials, repeated CTA | `TITLE, OFFER, DEADLINE, TESTIMONIAL_1..2, CTA_TEXT, HERO_IMAGE_URL` |
| 4 | Event / webinar | _TBD_ | Meta, LinkedIn, email | Date and agenda, speakers, registration form | `TITLE, DATE, AGENDA_1..3, SPEAKER_1, CTA_TEXT, HERO_IMAGE_URL` |
| 5 | Free audit (Astoundz) | _TBD_ | Astoundz's own campaigns, A18 | What the audit covers, proof, request form | `TITLE, SUBTITLE, AUDIT_ITEM_1..4, PROOF_HEADLINE, CTA_TEXT, HERO_IMAGE_URL` |

## Template rules
- Placeholder names: UPPERCASE letters, numbers and underscores inside `{{ }}`. URL placeholders **must** end in `_URL`.
- Every template includes the standard Gravity Form with hidden fields: `utm_source, utm_medium, utm_campaign, utm_content, utm_term, gclid, fbclid, ttclid`.
- Global Divi modules (header, footer, trust badges) stay global, so a brand change updates every page.
- Test each template with `python3 tools/wp_landing.py placeholders --template-id <ID>`.

## Lead form: "How did you hear about us?" (required on every A19 page and city page)
Gravity Forms dropdown, label **How did you hear about us?**, values (stored as-is in `leads.heard_about`):
`google_search` Google search · `google_maps` Google Maps · `facebook_instagram` Facebook or Instagram · `tiktok` TikTok ·
`friend_family` Friend or family · `yard_sign_truck` Yard sign or truck · `repeat_customer` I'm a past customer · `other` Other
(shows a short text field, max 120 characters → `heard_about_other`). On calls, the client's team asks the same question and
records it in the CRM field of the same name. Self-reported answers sit next to tracked sources; they don't replace them.
