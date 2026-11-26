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
