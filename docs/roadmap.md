# Roadmap (6 months)

| Phase | When | Deliverables | Agents added | Improvements / tools |
|---|---|---|---|---|
| 1. Foundation | Weeks 1–3 | Access (MCC, Business Manager, Business Center); API approvals; **Google Ads MCP and n8n installed**; context for 3 pilot clients; governance; UTM standard; first eval cases | A0, A1, A10 (read-only) | M2 starts · MCP · n8n |
| 2. Analysis | Weeks 4–6 | Automatic reports; daily alerts; **n8n flows: leads, alerts, data sync**; server-side tracking on pilots; forecast in the daily summary | + A3, A7, A12 | M4, M6 |
| 3. Creation | Weeks 7–9 | Paused builds with approval; automated media plan; learning library v1; **first landing page built by A19** | + A2, A4, A5, A6, A16, A17, A19 | M1, M7 |
| 4. Optimization | Weeks 10–13 | Optimizers N1 for 2 weeks, then N3 within limits; CRM integration; first agent scorecard; portal beta; **pacing controller and first bandit tests** | + A8, A9, A11 | M2, M5 beta, algorithms |
| 5. TikTok | Weeks 10–13 (parallel) | Business Center and Events API; TikTok pilot with 1–2 suitable clients | + A13, A14, A15 | — |
| 6. Scale & intelligence | Months 4–6 | Server-side tracking, library and portal for all clients; **CausalImpact** lift tests; **Meridian / PyMC-Marketing** for eligible clients; sales agent in use | + A18 | M3, M8 · measurement |

### WhatsApp alerts (approved Nov 2026) — 4 weeks, in parallel with phases 2–3
| Week | Deliverables |
|---|---|
| 1 | Dedicated number; Evolution API + Postgres + Redis on the n8n server; instance connected; account managers registered in Supabase; test send from n8n |
| 2 | Workflow 9 (router) with the P1 alerts: AL-02, 03, 05, 07, 09, 10, 11, 18, 21, 23; reminders and email fallback to the manager; workflow 11 (channel health); Supabase `alerts` tables + portal policy |
| 3 | P2/P3 alerts, daily and weekly digests; workflow 10 (OK, STATUS, APPROVE, REJECT, MUTE, HELP) |
| 4 | Threshold tuning with real data, noise review, export workflows to `n8n/workflows/` |

### Client assistant A20 (after the alerts rollout) — 4 weeks
| Week | Deliverables |
|---|---|
| 1 | Second WhatsApp number (official Cloud API recommended) and Evolution instance; recap template submitted to Meta; client contacts + consent in Supabase |
| 2 | Concierge service deployed; workflows 12 and 13; 2–3 pilot clients in **shadow** mode (drafts to managers) |
| 3 | Review drafts and tune the prompt/guardrails; first pilots switched to **live** |
| 4 | Roll out to all clients that opt in; monthly review of handoffs, guardrail blocks and client feedback |

## Success metrics

| Metric | Target | By |
|---|---|---|
| Hours saved per manager per week | 8–12 | 90 days |
| Accounts per manager | +50% at the same quality | 90 days |
| Time to detect a critical issue | < 24h | 90 days |
| Pilot clients' average CPA | −10% to −20% | 90 days |
| Overspend / account suspension incidents | 0 | Always |
| Lead reaches the CRM (n8n) | < 1 minute | Month 2 |
| Forecast vs. actual month-end spend (M6) | < 5% difference | Month 3 |
| Clients with server-side tracking (M4) | 100% of active clients | Month 4 |
| Average agent eval score (M2) | ≥ 90%, zero severe errors | Month 6 |
| Clients using the portal weekly (M5) | ≥ 70% | Month 6 |
| Lift tests completed (M3) | 1 per eligible client | Month 6 |
| Eligible clients with MMM | 100% | Month 6 |
| P1 alert: detection → WhatsApp | < 15 minutes | Alerts week 2 |
| P1 alert: time to OK | < 30 minutes | Alerts week 2 |
| P1/P2 alerts per day (agency-wide) | ≤ 5 | Alerts week 4 |
| False alarms | < 10% | Alerts week 4 |

_Targets are starting references. Adjust them after the pilot with real Astoundz data._

## Immediate next steps
1. Pick 3 pilot clients (one local business, one e-commerce, one B2B or real estate).
2. Confirm agency access: Google MCC, Meta Business Manager, TikTok Business Center.
3. Google Ads API developer token + Google Cloud project → Google Ads MCP (read-only) on the pilots.
4. Create the Meta app and the TikTok developer app.
5. Write the pilot clients' `context.md` with A1.
6. Define the UTM and event standard (M4) and the first 20 eval cases per agent (M2).
7. Stand up n8n on an agency server and build workflow 1 (real-time leads).
8. WordPress: install the A19 bridge mu-plugin on staging, create the `astoundz-a19` Editor user, and build the master templates.
