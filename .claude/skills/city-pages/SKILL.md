---
name: city-pages
description: Build "[service] in [city]" pages at scale for a local-service client on WordPress (A19 templates) - pick cities with demand, collect real local proof per city, pass the quality gate, create noindex drafts, then publish and index in small batches after QA and approval. Use for location/service-area pages, city pages, "near me" coverage or programmatic local SEO.
---

# City pages at scale

Adapted from the programmatic-seo skill of coreyhaines31/marketingskills (MIT; see third_party/marketingskills/NOTICE.md).
Client: $ARGUMENTS (ask if missing). Read `clients/<slug>/card.md` and `context.md` (service area, services, offers).
Full rules, columns and template placeholders: `playbooks/city-pages.md`.

**The one rule:** every page must be useful to someone in that city. A page that only swaps the city name is a doorway
page: Google demotes it and it can hurt the whole site. `tools/city_pages.py check` enforces this; don't work around it.

## Steps
1. **Pick cities (A3 research):** cities inside the client's real service area (where they actually work and can arrive
   on time), ordered by search demand for "[service] [city]" and "[service] near me" from those cities, and by the client's
   jobs there. Start with the 5-10 best. Skip cities with no demand or no jobs. One page per service × city, never two
   pages for the same search (cannibalization).
2. **Collect local proof (A1 + account manager, from the client):** for each city fill the CSV in `playbooks/city-pages.md`:
   a city-specific intro, a local note (housing stock, HOA rules, permits, weather damage patterns), 3+ neighborhoods,
   jobs completed there, a recent project, a real review (with the customer's permission), drive time, ZIP codes.
   Never invent numbers, reviews or projects. Missing proof = the page waits.
3. **Write (A4):** intros and local notes in the client's voice, different for each city (the gate measures similarity).
   No "guaranteed", "#1", "best in…", "cheapest".
4. **Gate:** `python3 tools/city_pages.py check --data <csv>`. Fix every FAIL. Nothing else runs until all pages pass.
5. **Hub page (A19):** one page per service (e.g. /roof-repair/) listing every city page, created first with
   `tools/wp_landing.py create ... --index` as a draft. Its page ID is the parent of the city pages.
6. **Create drafts:** `python3 tools/city_pages.py create --data <csv> --client-json <file> --service "<Service>"
   --hub-url <hub URL> --template-id <city template> --parent-id <hub id>` (max 10 per run; always noindex drafts with
   JSON-LD for Service + areaServed + breadcrumbs, and 3 cross-links to nearby cities).
7. **QA (A12):** `playbooks/city-pages.md` pre-launch checklist on every draft (unique title/H1/meta, local proof visible,
   links work, schema valid in Google's Rich Results Test, mobile speed, form with "How did you hear about us?").
8. **Approval:** APPROVAL NEEDED block per batch (pages, cities, what's unique on each). Then publish with
   `wp_landing.py publish --page-id <id> --confirm`, switch indexing on in Rank Math, add the batch to the sitemap.
   **At most 10 new pages per week** so quality can be checked and Google indexes them steadily.
9. **Monitor (weekly review):** indexed or not (Search Console), impressions and position for "[service] [city]", calls and
   forms from each page. After 8 weeks: improve pages with impressions but no clicks; merge or noindex pages with no
   impressions; add the next batch of cities only when the first batch is indexed.

## Output
A table per batch: city | slug | status (gate / draft / approved / live) | unique proof used | preview link.
Log each batch in the action log with a client_summary, e.g. "Published 5 new service-area pages for Katy, Cypress, ...".
