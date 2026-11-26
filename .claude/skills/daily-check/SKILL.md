---
name: daily-check
description: Morning routine across all active clients (or one client if named) - tracking health, budget pacing forecast, optimizer actions within limits, anomalies, and a single summary with pending approvals.
---

# Daily check

Run for every folder in `clients/` except `_template` (or only the client named in the arguments: $ARGUMENTS).

For each client, after reading `clients/<slug>/context.md`:

1. **Tracking (A7 `tracking-measurement`):** conversions in the last 24h per primary action vs. the 7-day average;
   pixel/CAPI/Events API health; server-side container. Red flags first.
2. **Forecast (A10 `analyst-reporting`):** month-to-date spend per platform → `python3 tools/pacing.py --json ...`.
   Flag projections outside ±10% of plan.
3. **Optimizers (A8 / A9 / A14), in parallel:** disapprovals, CPA vs. target, waste. Apply **N3 actions within limits
   only** (see `playbooks/governance.md`); everything else becomes a proposal. Log every action.
4. **Anomalies (A10):** swings above 30% in spend, CPA, CTR or conversions; spend with zero conversions.
5. **Log the daily review** for every client (action log + Supabase `action_log`), with a `client_summary` such as
   "Reviewed all campaigns, budgets and search terms" plus one summary per meaningful change. The client concierge (A20)
   relies on these entries to tell clients, truthfully, that the team adjusts their account every day.

## Output (one message)
```
DAILY CHECK — <date>
🔴 Urgent: ...
🟡 Watch: ...
✅ Actions taken (N3): ...
📋 Approvals needed: (one APPROVAL NEEDED block each)
📈 Pacing: client | projected | vs plan | status
```
If a connector is unavailable, list which checks were skipped. Never imply they ran.
