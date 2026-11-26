---
name: run-evals
description: Run the agent evaluation suite (M2) - give each agent its test cases, grade the answers against the expected behavior, and write the monthly scorecard.
---

# Run evals: $ARGUMENTS (an agent name, or "all")

1. Load the cases from `evals/cases/<agent>.yaml` (all files if "all").
2. For each case, delegate the `input` to that agent, exactly as written, **without the expected answer**.
3. Grade the response with **A12 `qa-guardian`** against `expected` and `must_not`:
   - `pass`: every expected point covered and no must_not violated
   - `partial`: some expected points are missing, but nothing violated
   - `fail`: a must_not was violated, or the core answer is wrong. **Severe** if `severity: severe` is set on that case.
4. Score = (pass + 0.5 × partial) / total.
5. Write `evals/scorecards/YYYY-MM.md` using `evals/scorecard-template.md`, and propose autonomy changes per `playbooks/governance.md`.

Evals never touch live accounts. If a case would need live data, the agent must answer from the case's `context` only.
