# Astoundz Client Portal

Status: **design under review** (prototype with sample data: login, overview, settings & access, agency access manager).
This folder holds the architecture and auth decisions; the web app is built after the layout is approved.

## Architecture (self-hosted)
```text
Browser ── HTTPS ──► Caddy/Nginx (agency server) ──► portal web app (Docker, Next.js + @supabase/ssr)
                                                        │  anon key + user session (RLS enforced)
                                                        │  server-only routes use the service role for admin actions
                                                        ▼
                                                     Supabase (Auth + Postgres + RLS)   ◄── n8n sync, agents, concierge
```
- **Web app:** Next.js (server rendering, so money figures are filtered on the server before they reach the browser), Docker, behind
  a reverse proxy with HTTPS on a subdomain such as `portal.astoundz.com`.
- **Supabase:** Supabase Cloud or self-hosted Supabase (Docker) on the same infrastructure. The schema works with both.
- **Secrets:** the service-role key lives only in the server environment. The browser gets the anon key and the user's session.

## Authentication (Supabase Auth)
| Feature | How |
|---|---|
| Email + password | `signInWithPassword`. Minimum 12 characters; enable leaked-password protection |
| Magic link | `signInWithOtp({ email })` ("Email me a sign-in link") |
| Password recovery | `resetPasswordForEmail(email, { redirectTo: 'https://portal.../auth/reset' })` → page calls `updateUser({ password })` and signs out other sessions |
| Invites | Server route: `auth.admin.inviteUserByEmail` + a `portal_invites` row (role, locations, money visibility, expiry). On first login the invite becomes a `portal_users` membership |
| 2-step verification | TOTP MFA (`mfa.enroll` / `challenge` / `verify`). Required for Owners and Approvers by default (`client_security_policy`) |
| Sessions | Inactivity timeout per client policy (default 12h); "Sign out of all other devices" |
| Lockout | Supabase rate limits + an app-level lock after 5 failed attempts for 15 min, logged in `access_audit` |
| Email | Custom SMTP with Astoundz-branded templates (invite, recovery, magic link, email change) |

Auth settings to configure: Site URL and redirect URLs = the portal domain only; email confirmations on; MFA (TOTP) enabled;
custom SMTP; JWT expiry 1h with refresh tokens.

## Roles
**Client side** (`portal_users.role`): **Owner** (everything + team and security) · **Approver** (sees everything, approves) · **Viewer** (results and activity, no approvals) · **Reports only** (PDF downloads; can expire). Extra scopes per person: locations, "can see money figures", access end date.

**Agency side** (`agency_staff.role`): **Super admin** (all clients) · **Account manager** (assigned clients) · **Analyst** (read-only, assigned clients).

Data access is enforced by **RLS** (`supabase/portal_auth.sql`, function `has_client_access`). Money visibility and location scopes are applied by
the server before rendering (RLS works on rows, not columns).

## Rule: hide indicators without data
The API returns `null` for any metric without a source (no CRM → no jobs/revenue/funnel steps/area map; a platform with no spend and no history →
no button, row or ads; one location → no location selector). The UI never renders a `null` metric, and never shows "0" for missing data.

## Access manager (agency)
Client portals list (status, users, 2-step coverage, last client login, WhatsApp assistant mode, manager) · per-client people (edit role, reset password,
require 2-step, sign out everywhere, resend/revoke invite) · security policy · "view portal as client" (read-only, logged) · suspend portal ·
staff roles · full audit log with export.

## Run order
1. `supabase/schema.sql` → 2. `supabase/portal_auth.sql` → 3. create the first super admin in `agency_staff` (SQL, once).

## Data access rules (enforced in the database)
- The portal reads metrics **only through the views** `portal_daily_metrics` and `portal_ad_daily_metrics`. The raw tables
  (`daily_metrics`, `ad_daily_metrics`) are not readable by signed-in users.
- Members without money access (`portal_users.can_see_money = false`) get `spend_usd` and `conv_value_usd` as null, and
  don't see forecasts or approvals. Members limited to some locations see only metric rows of those locations.
- Free text written by the team (activity log summaries, ad notes, WhatsApp messages) is not filtered: keep money amounts
  out of client-facing summaries when a client has members without money access.
- `tests/db/run.sh` checks these rules on a real Postgres in CI (18 checks).

## Ads page
`select * from portal_ad_summary(:client_id, :from, :to, :limit, :offset, :search)` returns every ad of the client
(active, paused, scheduled, in review) with its results for any period, 25 per page by default (max 100), and
`total_count` for the "Load more" button. It reads `portal_ad_daily_metrics`, so money and location rules still apply.
Reach, frequency and impression share come from `ad_period_stats` for the standard periods only (they can't be summed
over a custom range).
