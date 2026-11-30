---
name: weekly-review
description: Weekly routine - search term mining, creative fatigue review, lead quality, landing page tests, learning library updates, and the weekly client report drafts.
---

# Weekly review

Scope: all active clients, or the one named in the arguments: $ARGUMENTS

1. **Search terms (A8):** last 7 days. Add negatives (N3) and propose new keywords (N2).
2. **Creative fatigue (A9, A14):** list fatigued ads → request replacement variants from A4 (TikTok: new hooks every week for active ad groups). For a deeper read (delivery, changes, learning, placements, CPA drivers), run `/meta-review`, `/google-review` or `/tiktok-review <client>`.
3. **Lead quality (A11):** qualified rate and cost per qualified lead by campaign. Flag slow speed-to-lead.
4. **Landing pages (A17):** read the running tests; ask A19 for the next variants if needed.
5. **Experiments and learnings (A16):** update running tests (Supabase `experiments`, see below), use `tools/bandit.py` where relevant, and write learning cards for concluded ones.
6. **Weekly report (A10):** one-page draft per client in `clients/<slug>/reports/YYYY-MM-DD-weekly.md`, **for the manager to review**.
   **Numbers come from code:** run `python3 tools/snapshot.py period --client <slug> --from <Mon> --to <Sun>` and paste its table
   as is. Write only the commentary around it (what happened, why, what we did, what's next). Never retype or recompute numbers.
7. **New business (A18):** update the proposal pipeline status if there are active prospects.
8. **Ad notes (portal):** for each client's main ads (top 8 by spend), write or refresh the client-facing note
   "What we are doing with it" with `python3 tools/ad_notes.py set --client <slug> --platform <p> --ad-id <id> --note "..."`
   (one or two plain sentences, factual, positive, no promises; the tool rejects PII and guarantees).
9. **Client card:** refresh `clients/<slug>/card.md` (goals, limits, what works, what doesn't, open decisions, last 7 days in one line).
   The daily check reads only the card and the snapshot, so it must be current. Create it from `clients/_template/card.md` if missing.

Data: use `python3 tools/snapshot.py show --client <slug>` for the numbers it covers; query the platforms only for what it
doesn't (search terms, creatives, ad-level detail), with `tools/query_cache.py` before and after each query.

Output: a summary table per client (spend, results, CPA vs. target, top issue, next action) + approvals needed + report draft links.

## Report format (all client reports)
Three blocks, never mixed: **Facts** (numbers from code, no opinion) · **What we think is happening** (each with how we'll
check it) · **What we don't know yet** (missing or unreliable data and how we'll fix it). Label anything missing as missing;
never estimate a number to fill a gap. Include "How customers say they found you" (portal_leads.heard_about) next to the
platform numbers when the client has it.

## Tests and ad versions (shown in the portal)
- Every running test is a row in Supabase `experiments` (name, hypothesis "If we…, then <metric> will…, because…", metric,
  start and end dates). When it ends: status won / lost / inconclusive + a plain-English result_note. Internal-only tests:
  client_visible = false.
- Every change to an ad's copy or creative adds a row to `ad_versions` (version, date, what changed, why) and, a week later,
  its result_note.
