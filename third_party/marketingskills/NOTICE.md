# Adapted from coreyhaines31/marketingskills

Parts of this project are adapted from **Marketing Skills for AI Agents** by Corey Haines
(https://github.com/coreyhaines31/marketingskills), MIT License (copy in `LICENSE` here). Adapted 2026-11-26.

| Our file | Adapted from | What we changed |
|---|---|---|
| `.claude/skills/city-pages/SKILL.md`, `playbooks/city-pages.md`, `tools/city_pages.py` | `skills/programmatic-seo` (Locations playbook, core principles, pre-launch checklist) | Narrowed to "[service] in [city]" pages for local-service clients on WordPress/Divi; added a coded quality gate (local proof, similarity, banned claims, PII), JSON-LD, batch limits and the approval flow |
| Self-reported source ("How did you hear about us?") in `playbooks/landing-page-templates.md`, `supabase/schema.sql` (`leads`), portal Leads page | `skills/attribution` §4 Self-reported attribution | Pick-list for home services + "Other"; shown next to platform-reported numbers in the portal |
| Report format "Facts / What we think / What we don't know yet" | `skills/ads` audit guardrails (facts, hypotheses, missing data) | Applied to weekly and monthly client reports |
| Ad version history (`ad_versions`) | `skills/ad-creative` iteration log | Stored per ad and shown in the portal |
| Tests card (`experiments`) | `skills/ab-testing` hypothesis framework | Client-visible tests with hypothesis, metric and end date |

Partner and sponsored-tool recommendations from the source were not copied.
