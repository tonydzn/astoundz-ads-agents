# Clients

One folder per client: `clients/<client-slug>/`, created from `_template/` by `/onboard-client`.

**Client folders are git-ignored by default.** Only `_template/` and this README are versioned, so client data stays on
the agency machine/server. If you decide to version client folders in a private repo, update `.gitignore` deliberately
and never commit lead PII.

Structure:
```
clients/<slug>/
  context.md        # briefing, voice, goals, limits (read by every agent first)
  plans/            # audits, media plans, research, builds, test agenda
  creatives/        # copy decks, scripts, briefs, creator authorizations
  landing-pages/    # LP briefs and placeholder value files for A19
  reports/          # weekly and monthly reports
  action-log/       # YYYY-MM.md, every agent action
```
