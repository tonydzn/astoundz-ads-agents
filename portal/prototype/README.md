# Portal prototype (layout review)

Source files of the clickable prototype (sample data, fictional client). They are the reference for building the real
portal; they are not the production app.

- **Live prototype:** https://claude.ai/artifact/S1PwhoHez7bg4MWXQVT9Bi (private)
- **Format:** Design-canvas components (`*.dc.html` + `canvas.json`). They render inside the Design canvas, not as standalone pages.
  Logos referenced as `/_blob/...` are the uploaded copies of the files in `logo/`.

## v2 (current)

Rules: one question per screen; at most 4 big numbers; status always icon + text; color-blind-safe platform colors
(Google #2a78d6, Meta #eb6834, TikTok #1baf7a); brand red only for the brand; indicators without data are hidden.

| File | Screen |
|---|---|
| `ClientOverview.dc.html` | C1 Client overview: items needing OK, 4 KPIs vs previous period, leads per day, cost per lead by channel vs target, team activity, best ads |
| `ClientAds.dc.html` | C2 Ads ranked by leads, with thumbnail and detail panel |
| `ClientLeads.dc.html` | C3 Funnel with step rates, lead types, top areas, latest leads with CRM status |
| `ClientActivity.dc.html` | C4 Approvals, optimization timeline, requests to the team |
| `ClientBudget.dc.html` | C5 Monthly pacing, platform split, budget simulator, monthly reports |
| `ClientMobile.dc.html` | C6 Client overview on mobile |
| `MgrDashboard.dc.html` | G1 Portfolio: do-first list, client table (health, pacing, CPL vs target, last review) |
| `MgrClient.dc.html` | G2 Client page: setup status, ad accounts, people, alerts, WhatsApp assistant, limits |
| `MgrNewClient.dc.html` | G3 New client on one page with progress checklist |
| `ChangeHistory.dc.html` | G4 Change history with filters, details and undo |
| `AdminSettings.dc.html` | G5 Agency settings: credentials vault, defaults, system health |
| `Login.dc.html` | G6 Login states (client and staff) |

## v1 (archive, for comparison)

`Main`, `Mobile`, `Settings`, `Admin`, `AdminHome`, `AdminClient`, `AdminNewClient` and the `Review*` boards.
