---
name: daily-check
description: Morning routine across all active clients (or one client if named) - one analyst pass per client over the shared daily snapshot (numbers, pacing, signals), specialist actions only where needed, and a single summary with pending approvals.
---

# Daily check

Scope: every active client (or only the client named in the arguments: $ARGUMENTS). **Every client is reviewed every day.**
To keep token use low, the review reads data that was already fetched once (see "Data reuse" in CLAUDE.md).

## 1. Load the shared data (once, for all clients)
```bash
python3 tools/snapshot.py show            # all clients: yesterday, 7-day avg, month to date, pacing, signals
python3 tools/snapshot.py show --client <slug>   # one client
```
The snapshot also carries each platform's **account status, billing, disapproved ads and tracking health** from the
hourly intraday guard, so status problems show up as signals without extra platform queries. Spend, cap and status
alerts during the day are raised by the guard itself (every hour); the daily check doesn't need to repeat them.
If the snapshot for yesterday is missing (sync late), the command builds it. If Supabase is unreachable, say so,
fall back to platform queries for that run, and list it as skipped data in the output. Never imply data was read.

## 2. One analyst pass per client (A10 `analyst-reporting`)
For each client, the analyst reads **only** `clients/<slug>/card.md` + that client's snapshot block, then decides:
- **Nothing to act on:** note "ok" with the one or two numbers that matter (CPA vs target, pacing).
- **Something to check or change** (a signal, or anything the analyst notices beyond the rules): hand that specific item to
  the right specialist, and only that item:
  - tracking gaps → A7 `tracking-measurement`
  - Google / Meta / TikTok changes → A8 / A9 / A14
  - anomalies that need a forecast → `python3 tools/pacing.py --json ...`

Specialists query the platform only for what the snapshot doesn't cover (search terms, ad-level detail), try
`tools/query_cache.py get` first, and save compact results with `put`.

## 3. Act within limits
- **Before applying any change, confirm it with live platform data** (the snapshot is yesterday's).
- Apply **N3 actions within limits only** (see `playbooks/governance.md`); everything else becomes an approval request.
- Raise alerts from the catalog with `tools/send_alert.py` (one per problem).

## 4. Log the daily review for every client
Write the action log + Supabase `action_log` entry for **every** client reviewed, with this exact `client_summary`:
**"We reviewed budgets, pacing and results on every platform."**
If a platform had no data (signal `data_missing`) or a connector was down, name only the platforms actually reviewed
(e.g. "We reviewed budgets, pacing and results on Google and Meta.") and raise the matching alert.
Add one more `client_summary` per meaningful change actually made (e.g. "Blocked 6 irrelevant searches to focus budget on
homeowners"). The client assistant (A20) quotes only these entries, so never log a change that didn't happen.

## Output (one message)
```
DAILY CHECK — <date> · <n> clients reviewed · <n> with signals
🔴 Urgent: ...
🟡 Watch: ...
✅ Actions taken (N3): ...
📋 Approvals needed: (one APPROVAL NEEDED block each)
📈 Pacing: client | projected | vs plan | status
```
If a connector or the snapshot was unavailable, list which checks were skipped. Never imply they ran.
