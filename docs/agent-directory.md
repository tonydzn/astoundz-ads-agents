# Agent directory

| # | Subagent (`.claude/agents/`) | Layer | Mission | Autonomy | Model |
|---|---|---|---|---|---|
| A0 | *(main session, `CLAUDE.md`)* | Coordinate | Routes work, enforces rules, keeps client context | N1 | session model |
| A1 | `client-onboarding` | Plan | Briefing, account and site audit, client profile | N0/N1 | sonnet |
| A2 | `media-strategist` | Plan | Media plan, channel split, funnel, projections | N1 | opus |
| A3 | `research` | Plan | Keywords, negatives, competitor ads | N0 | sonnet |
| A4 | `creative-copywriter` | Create | Ad copy, video scripts, creative briefs | N2 | sonnet |
| A5 | `google-ads-builder` | Create | Builds Google campaigns (paused) | N2 | sonnet |
| A6 | `meta-ads-builder` | Create | Builds Meta campaigns (paused) | N2 | sonnet |
| A7 | `tracking-measurement` | Optimize | Pixels, CAPI, Events API, server-side GTM, offline conversions (M4) | N1/N2 | sonnet |
| A8 | `google-ads-optimizer` | Optimize | Search terms, negatives, waste, pacing | N3 within limits | sonnet |
| A9 | `meta-ads-optimizer` | Optimize | Creative fatigue, reallocation, scaling | N3 within limits | sonnet |
| A10 | `analyst-reporting` | Prove | Reports, anomalies, forecast (M6), portal (M5) | N1 | sonnet |
| A11 | `lead-quality-crm` | Prove | Lead routing and scoring, offline conversion loop | N2 | sonnet |
| A12 | `qa-guardian` | Prove | Pre-launch QA, policy, limits, agent evals (M2) | Can block | opus |
| A13 | `tiktok-ads-builder` | Create | Builds TikTok campaigns (paused) | N2 | sonnet |
| A14 | `tiktok-ads-optimizer` | Optimize | Hook retention, fast fatigue, scaling | N3 within limits | sonnet |
| A15 | `trends-creators` | Plan | Trends, creators, UGC briefs, Spark authorizations | N1 | sonnet |
| A16 | `experiments-learnings` | Optimize | Tests, bandits, incrementality (M3), MMM, learning library (M1) | N2 | opus |
| A17 | `landing-page-cro` | Create | Landing page strategy, briefs, CRO tests (M7) | N2 | sonnet |
| A18 | `new-business` | Plan | Prospect audits and proposals (M8) | N1 | opus |
| A19 | `wordpress-landing-builder` | Create | Builds landing pages in WordPress from master templates | N2 | sonnet |
| A20 | `client-concierge` | Client-facing | WhatsApp assistant for clients: daily recap and account Q&A (production: `concierge/` service on `claude-opus-5-5`) | Live within guardrails; shadow first | sonnet (drafting) |

Model aliases (`opus`, `sonnet`) always point to the latest version of that model family. Change them in each agent's front matter if needed.
