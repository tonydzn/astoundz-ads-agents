-- Astoundz Ads Agents — Supabase (Postgres) schema
-- Run in the Supabase SQL editor. Row Level Security is enabled on every table;
-- the agents and n8n use the service role, and the client portal reads through per-client policies.

create table if not exists clients (
  id            uuid primary key default gen_random_uuid(),
  slug          text unique not null,
  name          text not null,
  monthly_cap_usd numeric(12,2) not null default 0,
  active        boolean not null default true,
  created_at    timestamptz not null default now()
);

-- Portal users: maps an authenticated user to the client they may see.
create table if not exists portal_users (
  user_id   uuid primary key references auth.users(id) on delete cascade,
  client_id uuid not null references clients(id) on delete cascade
);

-- Daily metrics per platform/campaign (filled by n8n workflow 5).
create table if not exists daily_metrics (
  client_id    uuid not null references clients(id) on delete cascade,
  date         date not null,
  platform     text not null check (platform in ('google','meta','tiktok','ga4')),
  campaign_id  text not null,
  campaign_name text,
  spend_usd    numeric(12,2) not null default 0,
  impressions  bigint not null default 0,
  clicks       bigint not null default 0,
  conversions  numeric(12,2) not null default 0,
  conv_value_usd numeric(12,2) not null default 0,
  primary key (client_id, date, platform, campaign_id)
);

-- Month-end forecasts (A10, M6).
create table if not exists forecasts (
  id           bigint generated always as identity primary key,
  client_id    uuid not null references clients(id) on delete cascade,
  run_date     date not null,
  plan_usd     numeric(12,2) not null,
  projected_usd numeric(12,2) not null,
  deviation_pct numeric(6,2) not null,
  status       text not null,
  recommended_daily_usd numeric(12,2),
  created_at   timestamptz not null default now()
);

-- Every agent action (mirrors clients/<slug>/action-log).
create table if not exists action_log (
  id          bigint generated always as identity primary key,
  client_id   uuid references clients(id) on delete cascade,
  at          timestamptz not null default now(),
  agent       text not null,
  autonomy    text not null check (autonomy in ('N0','N1','N2','N3')),
  platform    text,
  action      text not null,
  evidence    text,
  before_val  text,
  after_val   text,
  rollback    text,
  approval_id bigint
);

-- Approval requests and decisions (n8n workflow 4).
create table if not exists approvals (
  id          bigint generated always as identity primary key,
  client_id   uuid references clients(id) on delete cascade,
  requested_at timestamptz not null default now(),
  requested_by text not null,
  summary     text not null,
  details     jsonb,
  status      text not null default 'pending' check (status in ('pending','approved','rejected','expired')),
  decided_by  text,
  decided_at  timestamptz
);

-- Cross-client learning library (A16, M1). Anonymized: no client reference by design.
create table if not exists learnings (
  id           text primary key,
  created_at   date not null default current_date,
  industry     text not null,
  platform     text not null,
  funnel_stage text,
  format       text,
  angle        text,
  metric       text,
  result       text not null,
  confidence   text not null check (confidence in ('high','medium','low')),
  status       text not null default 'active' check (status in ('active','archived')),
  body_md      text
);

-- Agent evaluation scores (A12, M2).
create table if not exists agent_scores (
  month        date not null,
  agent        text not null,
  cases        int not null,
  passed       int not null,
  partial      int not null,
  failed       int not null,
  severe_fails int not null default 0,
  score        numeric(5,2) not null,
  level        text,
  primary key (month, agent)
);

-- Short codes for approvals answered over WhatsApp (APPROVE <code> / REJECT <code>).
alter table approvals add column if not exists short_code text unique;
alter table approvals add column if not exists expires_at timestamptz;
alter table approvals add column if not exists channel text;           -- 'whatsapp' | 'portal' | 'claude'

-- ---------------------------------------------------------------- Alerts (WhatsApp via Evolution API + n8n)
-- One row per alert (deduplicated by dedupe_key while open). Shown in the client portal when client_visible = true.
create table if not exists alerts (
  id              text primary key,                 -- 5-char short code, e.g. A7K2P
  client_id       uuid references clients(id) on delete cascade,
  alert_code      text not null,                    -- AL-xx (config/alerts-catalog.json)
  severity        text not null check (severity in ('P1','P2','P3','P4')),
  platform        text,
  campaign        text,
  title           text not null,
  metric          text,
  value           text,
  threshold       text,
  evidence        text,
  action_taken    text,
  suggested_action text,
  link            text,
  source_agent    text,
  client_visible  boolean not null default true,
  dedupe_key      text not null,
  occurrences     int not null default 1,
  status          text not null default 'open'
                  check (status in ('open','acknowledged','resolved','suppressed')),
  detected_at     timestamptz not null,
  first_sent_at   timestamptz,
  acknowledged_by text,
  acknowledged_at timestamptz,
  resolved_at     timestamptz,
  created_at      timestamptz not null default now()
);
create index if not exists alerts_client_detected on alerts (client_id, detected_at desc);
create unique index if not exists alerts_open_dedupe on alerts (dedupe_key) where status in ('open','acknowledged');

-- Account managers who receive alerts (WhatsApp DM), one active row per client.
-- Phone numbers live here, never in the repository.
create table if not exists alert_recipients (
  id            bigint generated always as identity primary key,
  name          text not null,
  kind          text not null default 'person' check (kind in ('person')),
  whatsapp_jid  text not null,                      -- <country><number>@s.whatsapp.net
  email         text,                               -- P1 fallback channel
  client_id     uuid not null references clients(id) on delete cascade,   -- the client this manager handles
  receives      text[] not null default '{P1,P2,P3,P4}',
  can_approve   boolean not null default true,
  allow_commands boolean not null default true,
  muted_until   timestamptz,
  active        boolean not null default true
);

-- Exactly one active account manager per client receives that client's alerts.
create unique index if not exists alert_recipients_one_manager on alert_recipients (client_id) where active;

-- Delivery and lifecycle events: sent, queued, reminder, acknowledged, resolved, command, failed, suppressed.
create table if not exists alert_events (
  id          bigint generated always as identity primary key,
  alert_id    text references alerts(id) on delete cascade,
  at          timestamptz not null default now(),
  event       text not null check (event in ('sent','queued','reminder','acknowledged',
                                             'resolved','command','failed','suppressed')),
  channel     text,                                 -- whatsapp | email | portal
  recipient_id bigint references alert_recipients(id) on delete set null,
  detail      jsonb
);

-- ---------------------------------------------------------------- A20 Client Concierge (WhatsApp)
alter table clients add column if not exists monthly_plan_usd numeric(12,2);
alter table clients add column if not exists target_cpa_usd numeric(12,2);
alter table clients add column if not exists target_roas numeric(6,2);
alter table clients add column if not exists timezone text not null default 'America/Chicago';
-- off = assistant doesn't answer; shadow = drafts go to the account manager only; live = replies go to the client
alter table clients add column if not exists concierge_mode text not null default 'off'
  check (concierge_mode in ('off','shadow','live'));

-- Client-friendly, plain-English summary of an action. Only entries with a summary can be quoted to the client.
alter table action_log add column if not exists client_summary text;

-- Client contacts allowed to talk to the assistant, identified by phone number.
create table if not exists client_contacts (
  id            bigint generated always as identity primary key,
  client_id     uuid not null references clients(id) on delete cascade,
  name          text not null,
  phone         text not null,                     -- E.164, e.g. +17135550100
  role          text,                              -- owner, marketing manager, ...
  receives_daily_report boolean not null default true,
  opted_in_at   timestamptz not null default now(),-- consent to receive WhatsApp messages
  active        boolean not null default true,
  unique (client_id, phone)
);

-- Conversation log (shown to the client in the portal).
create table if not exists concierge_messages (
  id          bigint generated always as identity primary key,
  client_id   uuid references clients(id) on delete cascade,
  contact_id  bigint references client_contacts(id) on delete set null,
  at          timestamptz not null default now(),
  direction   text not null check (direction in ('in','out')),
  kind        text not null default 'chat' check (kind in ('chat','daily_report','command','draft')),  -- draft = shadow mode, never sent
  text        text not null
);
create index if not exists concierge_messages_contact_at on concierge_messages (contact_id, at desc);

-- Guardrail findings and unknown-number events (internal only, never shown in the portal).
create table if not exists concierge_flags (
  id          bigint generated always as identity primary key,
  message_id  bigint references concierge_messages(id) on delete cascade,
  at          timestamptz not null default now(),
  flag        text not null
);

alter table client_contacts    enable row level security;
alter table concierge_messages enable row level security;
alter table concierge_flags    enable row level security;  -- internal: no policies
create policy portal_read_concierge on concierge_messages for select
  using (kind <> 'draft' and client_id in (select client_id from portal_users where user_id = auth.uid()));

-- Internal client row for agency-level alerts (e.g. AL-27 unknown numbers). Give it an alert_recipients row
-- (the agency admin) so those alerts reach someone. AGENCY_CLIENT_SLUG in the concierge env must match the slug.
insert into clients (slug, name, monthly_cap_usd, active) values ('astoundz', 'Astoundz (internal)', 0, true)
  on conflict (slug) do nothing;

-- Row Level Security
alter table alerts           enable row level security;
alter table alert_recipients enable row level security;
alter table alert_events     enable row level security;
alter table clients        enable row level security;
alter table portal_users   enable row level security;
-- Ad-level results for the portal's Ads page (synced daily by n8n workflow 5, same run as daily_metrics).
-- Additive numbers only: they can be summed over any period.
create table if not exists ad_daily_metrics (
  client_id      uuid not null references clients(id) on delete cascade,
  date           date not null,
  platform       text not null check (platform in ('google','meta','tiktok')),
  campaign_id    text not null,
  ad_id          text not null,
  spend_usd      numeric(12,2) not null default 0,
  impressions    bigint not null default 0,
  clicks         bigint not null default 0,
  conversions    numeric(12,2) not null default 0,
  conv_value_usd numeric(12,2) not null default 0,
  video_views    bigint,                               -- Meta/TikTok video ads
  primary key (client_id, date, platform, ad_id)
);
create index if not exists ad_daily_metrics_client_date on ad_daily_metrics (client_id, date);

-- One row per ad: name, format and preview image (stored in Supabase Storage, never hot-linked to the platform).
create table if not exists ads (
  client_id     uuid not null references clients(id) on delete cascade,
  platform      text not null check (platform in ('google','meta','tiktok')),
  ad_id         text not null,
  campaign_id   text not null,
  name          text not null,
  ad_type       text,                                  -- Search ad, Performance Max, Reel, Video, Image...
  status        text,                                  -- active | paused | removed
  thumbnail_url text,
  team_note     text,                                  -- "What we are doing with it" (written by the team, client-facing)
  updated_at    timestamptz not null default now(),
  primary key (client_id, platform, ad_id)
);

-- Non-additive numbers (reach, frequency, impression share) can't be summed across days: the sync asks the
-- platform for each standard period (yesterday, last 7 days, this month, last month) and stores the result here.
create table if not exists ad_period_stats (
  client_id         uuid not null references clients(id) on delete cascade,
  platform          text not null check (platform in ('google','meta','tiktok')),
  ad_id             text not null,
  period            text not null check (period in ('yesterday','last_7d','this_month','last_month')),
  reach             bigint,
  frequency         numeric(6,2),
  impression_share  numeric(5,2),                      -- Google Search, %
  top_of_page_rate  numeric(5,2),                      -- Google Search, %
  updated_at        timestamptz not null default now(),
  primary key (client_id, platform, ad_id, period)
);

-- Token use per model call (concierge) or per routine run (Claude Code headless), to follow AI cost month by month.
-- Internal: staff only (policy in portal_auth.sql). No message text is stored.
create table if not exists llm_usage (
  id            bigint generated always as identity primary key,
  at            timestamptz not null default now(),
  component     text not null,                      -- concierge | claude-code
  task          text,                               -- report | chat | retry | daily-check | weekly-review ...
  model         text,
  client_id     uuid references clients(id) on delete set null,
  input_tokens  bigint,
  output_tokens bigint,
  cache_read_input_tokens     bigint,
  cache_creation_input_tokens bigint,
  cost_usd      numeric(10,4)                       -- when the tool reports it (Claude Code JSON output)
);
create index if not exists llm_usage_at on llm_usage (at);
alter table llm_usage enable row level security;

-- Leads (synced from the CRM / lead forms by n8n workflow 1). Only a display name ("Linda P."): no phone, email or address.
-- heard_about = the lead's own answer to "How did you hear about us?" (self-reported source), next to the tracked source.
create table if not exists leads (
  id              bigint generated always as identity primary key,
  client_id       uuid not null references clients(id) on delete cascade,
  created_at      timestamptz not null default now(),
  channel         text not null check (channel in ('call','form','lead_form','chat','other')),
  tracked_source  text check (tracked_source in ('google','meta','tiktok','organic','direct','referral','other')),
  campaign_id     text,
  area            text,
  crm_status      text,                          -- new | contacted | estimate | won | lost
  job_value_usd   numeric(12,2),
  heard_about     text check (heard_about in ('google_search','google_maps','facebook_instagram','tiktok','friend_family',
                                              'yard_sign_truck','repeat_customer','other')),
  heard_about_other text check (char_length(heard_about_other) <= 120),
  display_name    text check (char_length(display_name) <= 40)
);
create index if not exists leads_client_created on leads (client_id, created_at desc);

-- Tests the team runs (A16). Client-visible ones appear in the portal's Activity page.
create table if not exists experiments (
  id            bigint generated always as identity primary key,
  client_id     uuid not null references clients(id) on delete cascade,
  name          text not null,
  hypothesis    text not null,                    -- "If we ..., then <metric> will <direction>, because ..."
  metric        text not null,
  platform      text,
  started_on    date not null,
  ends_on       date,
  status        text not null default 'running' check (status in ('planned','running','won','lost','inconclusive','stopped')),
  result_note   text,                             -- plain English, written when it ends
  client_visible boolean not null default true
);

-- Version history of each ad (A4 iteration log): what changed, why, and how it did.
create table if not exists ad_versions (
  client_id    uuid not null references clients(id) on delete cascade,
  platform     text not null check (platform in ('google','meta','tiktok')),
  ad_id        text not null,
  version      int not null,
  changed_on   date not null,
  what_changed text not null,
  why          text not null,
  result_note  text,
  primary key (client_id, platform, ad_id, version)
);

-- Latest intraday check per client and platform (n8n workflow 14, hourly). Read by tools/intraday_guard.py (alerts,
-- auto-pause at the cap) and by the morning snapshot (account status, billing, disapprovals, tracking). Internal only.
create table if not exists intraday_status (
  client_id      uuid not null references clients(id) on delete cascade,
  platform       text not null check (platform in ('google','meta','tiktok')),
  checked_at     timestamptz not null default now(),
  spend_today    numeric(12,2) not null default 0,
  daily_budget   numeric(12,2),
  impressions_today bigint,
  account_status text,                       -- active | suspended | under_review | disabled ...
  billing_ok     boolean,
  billing_note   text,
  disapproved_ads int not null default 0,
  active_ads     int,
  campaigns_no_delivery_6h int not null default 0,
  tracking_ok    boolean,
  tracking_note  text,
  primary key (client_id, platform)
);
alter table intraday_status enable row level security;

-- Daily client snapshot (tools/snapshot.py): one compact view per client and data day, built after the sync and read
-- by every agent and routine, so the same numbers are fetched once. Internal: no portal policy.
create table if not exists client_snapshots (
  client_id     uuid not null references clients(id) on delete cascade,
  date          date not null,
  payload       jsonb not null,
  signals_count int not null default 0,
  created_at    timestamptz not null default now(),
  primary key (client_id, date)
);
alter table client_snapshots enable row level security;

alter table daily_metrics  enable row level security;
alter table ad_daily_metrics enable row level security;
alter table leads            enable row level security;
alter table experiments      enable row level security;
alter table ad_versions      enable row level security;
alter table ads              enable row level security;
alter table ad_period_stats  enable row level security;
alter table forecasts      enable row level security;
alter table action_log     enable row level security;
alter table approvals      enable row level security;
alter table learnings      enable row level security;
alter table agent_scores   enable row level security;

-- Portal users can read only their own client's data.
create policy portal_read_client on clients for select
  using (id in (select client_id from portal_users where user_id = auth.uid()));
create policy portal_read_metrics on daily_metrics for select
  using (client_id in (select client_id from portal_users where user_id = auth.uid()));
create policy portal_read_ad_metrics on ad_daily_metrics for select
  using (client_id in (select client_id from portal_users where user_id = auth.uid()));
create policy portal_read_ads on ads for select
  using (client_id in (select client_id from portal_users where user_id = auth.uid()));
create policy portal_read_ad_stats on ad_period_stats for select
  using (client_id in (select client_id from portal_users where user_id = auth.uid()));
create policy portal_read_forecasts on forecasts for select
  using (client_id in (select client_id from portal_users where user_id = auth.uid()));
create policy portal_read_actions on action_log for select
  using (client_id in (select client_id from portal_users where user_id = auth.uid()));
create policy portal_read_approvals on approvals for select
  using (client_id in (select client_id from portal_users where user_id = auth.uid()));
create policy portal_read_self on portal_users for select
  using (user_id = auth.uid());
-- Alert log in the client portal: only the client's own, client-visible alerts.
create policy portal_read_alerts on alerts for select
  using (client_visible
         and client_id in (select client_id from portal_users where user_id = auth.uid()));
-- learnings, agent_scores, alert_recipients, alert_events: internal only (no policies → service role only).
