# Experiment plan — {{client}} — {{name}}

| Field | Value |
|---|---|
| Type | A/B · bandit (3+ variants) · geo holdout · conversion lift · remarketing holdout |
| Hypothesis | If we ___, then ___ will improve, because ___ |
| Primary metric | e.g. CPA, conversion rate, incremental conversions |
| Guardrail metrics | e.g. lead quality, spend, CTR |
| Variable tested | **One only** (e.g. hook, angle, offer, audience, landing page). Everything else is held constant |
| Held constant | List what must not change during the test (budget, audience, placements, page, event) |
| Variants / cells | |
| Budget (approved) | Bandits move budget only inside this amount |
| Minimum detectable effect | e.g. 15% relative |
| Sample size / duration | Calculated before launch (2–6 weeks for lift tests) |
| Stop rules | e.g. stop a variant if P(best) < 5% after ≥ 300 trials |
| Analysis | Platform tool, `tools/bandit.py`, CausalImpact (geo) |
| Approved by | |

## Results
| Variant | Trials | Successes | Rate | P(best) / lift | CI |
|---|---|---|---|---|---|

## Decision
Winner / no difference / inconclusive, and what we'll do next.

## Learning card
Link to the card created in the learning library.
