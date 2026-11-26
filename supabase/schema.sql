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

-- Row Level Security
alter table clients        enable row level security;
alter table portal_users   enable row level security;
alter table daily_metrics  enable row level security;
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
create policy portal_read_forecasts on forecasts for select
  using (client_id in (select client_id from portal_users where user_id = auth.uid()));
create policy portal_read_actions on action_log for select
  using (client_id in (select client_id from portal_users where user_id = auth.uid()));
create policy portal_read_approvals on approvals for select
  using (client_id in (select client_id from portal_users where user_id = auth.uid()));
create policy portal_read_self on portal_users for select
  using (user_id = auth.uid());
-- learnings and agent_scores: internal only (no policies → service role only).
