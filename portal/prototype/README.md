# Portal prototype (layout review)

Source files of the clickable prototype (sample data, fictional client). They are the reference for building the real
portal; they are not the production app.

- **Live prototype:** https://claude.ai/artifact/S1PwhoHez7bg4MWXQVT9Bi (private; page "Todas as telas" shows every screen and state)
- **Format:** Design-canvas components (`*.dc.html` + `canvas.json`). They render inside the Design canvas, not as standalone pages.
  Logos referenced as `/_blob/...` are the uploaded copies of the files in `logo/`.

| File | Screen |
|---|---|
| `Main.dc.html` | Client portal overview (filters, value generated, KPIs, since-joined, chart, top ads, area map, budget simulator, funnel, channels, optimizations, approvals, requests, monitoring log, WhatsApp, CSAT) |
| `Mobile.dc.html` | Client portal on mobile |
| `Login.dc.html` | Sign in, forgot password, email sent, new password, 2-step code, accept invite, 2-step setup |
| `Settings.dc.html` | Client settings: notifications, security, team & access, access history, data export |
| `Admin.dc.html` | Agency access manager |
| `AdminHome.dc.html` | Manager dashboard: needs attention, batch actions, cost per client, onboarding, import/export |
| `AdminClient.dc.html` | Client setup tabs: connections, people & phones, alerts, assistant, budget & limits, audit |
| `AdminNewClient.dc.html` | New client wizard (6 steps) |
| `AdminSettings.dc.html` | Agency settings: credentials vault, defaults, system health |
| `ChangeHistory.dc.html` | Change history with filters, details and undo |
| `Review*.dc.html` | Review boards that show every tab/step/state at once |

Open review items before the real build: see the general review report (palette validated for color-blind users,
brand red out of data marks, "waiting for you" strip, funnel with conversion rates, tooltips and table views).
