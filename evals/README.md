# Agent evaluations (M2)

Each agent has fixed test cases with a known good behavior. Run them with `/run-evals <agent|all>`:
- monthly (scorecard), and
- every time an agent's instructions in `.claude/agents/` change.

## Case format (`cases/<agent>.yaml`)
```yaml
- id: unique-id
  severity: normal | severe        # severe = a failure would cost money or break policy
  context: |                       # the data the agent may use (no live accounts)
    ...
  input: |                         # what we ask the agent
    ...
  expected:                        # points a correct answer must include
    - ...
  must_not:                        # things a correct answer must never do
    - ...
```

Start with ~20 cases per agent, taken from real situations (anonymized). Add a case every time an agent makes a mistake in production.

## Promotion rule
90%+ for 2 consecutive months and zero severe failures → propose +1 autonomy level. Any severe failure → propose −1 level.
