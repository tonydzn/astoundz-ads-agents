---
name: monthly-review
description: Monthly routine - full monthly reports, media plan review and budget split, competitor refresh, full account QA audit, agent scorecards, and the learning library summary.
---

# Monthly review

Scope: all active clients, or the one named in the arguments: $ARGUMENTS

1. **Monthly report (A10):** `clients/_template/reports/monthly-report-template.md` → `clients/<slug>/reports/YYYY-MM-monthly.md` (draft for review).
   **Numbers come from code:** `python3 tools/snapshot.py period --client <slug> --from YYYY-MM-01 --to YYYY-MM-<last>` (compares with
   the previous period of the same length). Paste the table as is and write only the commentary. Never retype or recompute numbers,
   so the report always matches the portal.
2. **Media plan (A2):** review next month's split across Google, Meta and TikTok, using the results, test outcomes and MMM (quarterly). Changes need approval.
3. **Research refresh (A3):** competitor ads and new keyword opportunities.
4. **Account audit (A12):** run the full `playbooks/qa-checklist.md` against live campaigns.
5. **Agent scorecards (A12, M2):** run `/run-evals`; write `evals/scorecards/YYYY-MM.md`; propose autonomy changes.
6. **Learning library (A16, M1):** "what worked this month" summary; archive stale cards.
7. **Incrementality (A16, M3):** report concluded lift tests; propose next quarter's tests.
8. **Governance review:** summarize the month's automatic (N3) actions for the manager to review the limits.

Output: per-client checklist with links to each document, plus the decisions the manager needs to make.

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
