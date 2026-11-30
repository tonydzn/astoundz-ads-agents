# Evidence file (`evidence.json`)

Analyses write their findings here **before** any narrative is written. Reports, approval requests and client summaries
quote this file; A12 checks it. Used by `/meta-review`, `/google-review` and `/tiktok-review` (shared rules: `playbooks/account-review.md`).

Path: `clients/<slug>/reviews/YYYY-MM-DD-<platform>-evidence.json`. Aggregates only, never lead PII.

```json
{
  "client": "acme-roofing",
  "platform": "meta",
  "created": "2026-11-30",
  "window": {"from": "2026-11-16", "to": "2026-11-29", "compare_from": "2026-11-02", "compare_to": "2026-11-15"},
  "currency": "USD",
  "targets": {"primary_kpi": "cpa", "target_cpa": 85, "monthly_cap": 6000, "conversion_lag_days": 3},
  "changes": [
    {"date": "2026-11-21", "entity": "adset:123", "type": "budget", "old": "5000", "new": "7000", "author": "A9"}
  ],
  "findings": [
    {
      "id": "F1",
      "block": "delivery",
      "title": "CPA +38% driven by CPM, not creative",
      "evidence": [
        {"id": "E1", "source": "meta:insights", "entity": "campaign:456", "metric": "cpm", "window": "current",
         "value": 24.1, "compare_value": 16.9},
        {"id": "E2", "source": "meta:insights", "entity": "campaign:456", "metric": "ctr", "window": "current",
         "value": 1.42, "compare_value": 1.45}
      ],
      "related_changes": ["2026-11-21 adset:123 budget"],
      "cause": "Auction got more expensive (CPM +43%); CTR and CVR flat.",
      "immature_days_excluded": true,
      "impact": 3,
      "confidence": 2,
      "priority": 6,
      "owner": "A9",
      "autonomy": "N2",
      "proposed_action": "Broaden the audience on adset 123 instead of raising budget further.",
      "status": "proposed"
    }
  ],
  "skipped": ["dataset quality: connector unavailable"]
}
```

## Fields
- `platform`: `meta` | `google` | `tiktok`. `currency`: the account currency; all money in the file is in it.
- `source`: where the number came from (`snapshot`, `meta:insights`, `meta:activity_log`, `google:gaql:<resource>`, `tiktok:<report>`,
  `export:<file>`, `crm`, ...).
  Numbers are copied from the tool output, never retyped or estimated.
- `impact` (1–3): 1 = under 5% of monthly spend affected · 2 = 5–20% · 3 = over 20%, or a tracking/policy/cap risk.
- `confidence` (1–3): 1 = anecdotal / immature data · 2 = consistent over the window · 3 = confirmed by a test or by two independent sources.
- `priority = impact × confidence` (1–9). Sort findings by it.
- `owner`: one agent (A2, A4, A7, A8, A9, A11, A14, A15, A16, A17) or the account manager. `autonomy`: N1 / N2 / N3 per `playbooks/governance.md`.
- `status`: `proposed` → `approved` / `rejected` → `done` (updated by whoever applies it).
- `skipped`: anything that could not be checked. Say it; never fill the gap with a guess.

## Rules
1. A finding without at least one `evidence` item is removed.
2. A finding about a performance change lists any `changes` in the same window in `related_changes` (or `[]` after checking).
3. Findings that rely on the last `conversion_lag_days` must set `immature_days_excluded` and lower `confidence` to 1 if they don't exclude them.
