# Architecture

```mermaid
flowchart TD
    H[Human: account manager<br/>approves, decides, talks to clients] --> A0
    A0[A0 Orchestrator<br/>CLAUDE.md] --> PLAN & CREATE & OPT & PROVE
    subgraph PLAN[Plan]
      A1[A1 Onboarding] --- A2[A2 Strategist] --- A3[A3 Research] --- A15[A15 Trends & Creators] --- A18[A18 New Business]
    end
    subgraph CREATE[Create]
      A4[A4 Creative] --- A5[A5 Google Builder] --- A6[A6 Meta Builder] --- A13[A13 TikTok Builder] --- A17[A17 LP & CRO] --- A19[A19 WordPress Builder]
    end
    subgraph OPT[Optimize]
      A7[A7 Tracking] --- A8[A8 Google Opt] --- A9[A9 Meta Opt] --- A14[A14 TikTok Opt] --- A16[A16 Experiments]
    end
    subgraph PROVE[Prove]
      A10[A10 Analyst] --- A11[A11 Leads/CRM] --- A12[A12 QA Guardian]
    end
    PLAN & CREATE & OPT & PROVE --> INT
    INT[Intelligence layer<br/>M1 Library · M2 Evals · M3 Incrementality · M4 Server-side tracking<br/>M5 Portal · M6 Predictive budget · M7 Landing pages · M8 Sales]
    INT --> TOOLS
    TOOLS[Tools: Google Ads MCP read-only · Adspirer/Meta connector · TikTok API · WordPress REST · n8n · Supabase · GTM server-side]
    TOOLS --> G[Google Ads via MCC] & M[Meta via Business Manager] & T[TikTok via Business Center] & W[WordPress / Divi]
    INT --> AL[Alert router - n8n wf 9]
    AL --> EVO[Evolution API] --> WA[WhatsApp DM: client's account manager, 24/7]
    AL --> PORTAL[Client portal alert log]
    WA -. replies .-> CMD[n8n wf 10: OK / APPROVE / REJECT / STATUS] --> H
    CL[Client on WhatsApp] <--> EVO2[Evolution instance astoundz-clients] <--> W12[n8n wf 12/13] <--> A20[A20 Concierge service<br/>facts → Claude → guardrails]
    A20 --> PORTAL
```

## Campaign lifecycle
Brief → plan → creatives → build (paused) → **QA** → **human approval** → activate → optimize → report → learn (continuous loop).

## Intelligence layer (M1–M8)

| # | Improvement | Owner | Where it lives |
|---|---|---|---|
| M1 | Learning library | A16 | `learnings/`, Supabase `learnings` |
| M2 | Agent evaluation | A12 | `evals/`, `/run-evals`, Supabase `agent_scores` |
| M3 | Incrementality tests | A16 | `experiments/`, `measurement/` |
| M4 | Server-side tracking | A7 | `tracking/`, `playbooks/utm-and-events.md` |
| M5 | Live client portal | A10 | Supabase (RLS per client) + web front end |
| M6 | Predictive budget | A10 | `tools/pacing.py`, Supabase `forecasts` |
| M7 | Landing pages & CRO | A17 (+A19 builds) | `playbooks/landing-page-templates.md`, `tools/wp_landing.py` |
| M8 | Agency sales agent | A18 | `sales/`, `/prospect-audit` |

## Advanced tools
- **Google Ads MCP (official):** `.mcp.json`, read-only via `tools_config.yaml`. Mutations need propose + confirm (checksum) even if enabled later.
- **Measurement:** CausalImpact, Meridian, PyMC-Marketing (`measurement/`).
- **Algorithms:** Thompson-sampling bandit (`tools/bandit.py`), budget pacing controller (`tools/pacing.py`), stop-loss rules.
- **n8n:** 11 workflows (`n8n/README.md`).
- **Alerts:** 25 alert codes → n8n alert router → **Evolution API (WhatsApp, Baileys)** → the client's account manager only (24/7),
  in English; every alert logged in Supabase and shown in the client portal (`playbooks/alerts.md`, `evolution/`).

## Division of labor
- **Agents** do work that needs judgment: analysis, writing, planning, diagnosing.
- **n8n** does repeatable plumbing: moving leads, syncing data, sending alerts, scheduling, approvals.
- **Humans** decide: budgets beyond limits, strategy, launches, anything client-facing.
