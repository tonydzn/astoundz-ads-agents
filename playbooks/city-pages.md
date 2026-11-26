# City pages ("[service] in [city]") — playbook

Adapted from coreyhaines31/marketingskills `programmatic-seo` (MIT; third_party/marketingskills/NOTICE.md).
Skill: `.claude/skills/city-pages/SKILL.md` · Tool: `tools/city_pages.py`.

## Why and when
Local-service clients win searches like "roof repair Katy" or "AC repair near me" from a city. One good page per service ×
city they really serve can bring calls at no ad cost and lower paid CPCs (better landing-page relevance).
Don't build them for cities the client doesn't serve, or without real local proof.

## URL, titles and structure
- URL: `/<service>/<city>/` (hub page `/<service>/` is the parent). Subfolders on the main domain, never a subdomain.
- Title (≤ 60): `<Service> in <City>, <ST> | <Business>` · Meta (≤ 158): service + local proof + offer.
- H1: `<Service> in <City>, <ST>`. One H1 per page.
- Sections (template): H1 + intro → local note → neighborhoods / ZIPs served → recent project in the city → review →
  jobs completed + drive time → offer + form (with "How did you hear about us?") → nearby cities (3 links) → FAQ (optional).
- Empty optional fields hide their section (Divi conditional display). Never fill them with generic text.

## CSV columns (one row per city)
| Column | Required | What goes in it |
|---|---|---|
| city, state, slug | yes | "Katy", "TX", "katy" |
| intro | yes, ≥ 40 words | Written for that city: who lives there, typical homes, what they ask for |
| local_note | yes, ≥ 25 words | Local conditions: hail/wind history, HOA rules, permit office, older housing stock… |
| neighborhoods | proof | At least 3, separated by `;` |
| jobs_completed | proof | Whole number, from the client's records |
| recent_project | proof | One or two sentences about a real job in that city (no customer names or addresses) |
| review_quote, review_name | proof | A real review from that city; name as "Linda P."; customer permission on file |
| drive_minutes | proof | Typical drive time from the shop |
| zip_codes | proof | ZIPs served, separated by `;` |

Each page needs **at least 3 proof columns**. The gate also fails a page when its intro + local note shares more than
50% of its phrasing with another page, repeats a review, has an email/phone, or makes claims we can't prove.

## Template placeholders (A19 city template)
`{{H1}}` `{{INTRO}}` `{{LOCAL_NOTE}}` `{{NEIGHBORHOODS}}` `{{ZIP_CODES}}` `{{RECENT_PROJECT}}` `{{REVIEW_QUOTE}}` `{{REVIEW_NAME}}`
`{{JOBS_COMPLETED}}` `{{DRIVE_TIME}}` `{{SERVICE}}` `{{CITY}}` `{{STATE}}` `{{NEARBY_1_NAME}}` `{{NEARBY_1_URL}}` … `{{NEARBY_3_URL}}`
(Title and meta go to Rank Math: `{{SEO_TITLE}}`, `{{META_DESCRIPTION}}`.) JSON-LD (Service + areaServed + BreadcrumbList)
is stored in the page meta and printed by the A19 Bridge mu-plugin (v1.1.0+). No review stars markup (Google ignores
self-serving reviews for local businesses).

## Pre-launch checklist (A12)
- [ ] Gate passed; local proof visible on the page; nothing invented
- [ ] Unique title, meta and H1; heading order correct
- [ ] Phone and form work; form has "How did you hear about us?"
- [ ] 3 nearby-city links work; hub page links to the page; page in the sitemap after publishing
- [ ] JSON-LD valid (Rich Results Test); mobile PageSpeed ≥ 50
- [ ] Not targeting the same search as another page of the site

## After launch
Weekly: indexed? impressions, position and clicks for "[service] [city]" (Search Console), calls/forms per page.
At 8 weeks: improve, merge or noindex weak pages before adding more cities. Max 10 new pages per week.
