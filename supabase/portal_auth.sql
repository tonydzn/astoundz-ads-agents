-- Astoundz Client Portal: authentication, roles and access control
-- Run AFTER supabase/schema.sql. Uses Supabase Auth (auth.users) for email/password, magic links,
-- password recovery, invites and TOTP 2-step verification. Admin actions (invite, reset, suspend)
-- run server-side with the service role; the browser only ever uses the anon key + the user's session.

-- ---------------------------------------------------------------- agency staff
create table if not exists agency_staff (
  user_id    uuid primary key references auth.users(id) on delete cascade,
  name       text not null,
  role       text not null check (role in ('super_admin','account_manager','analyst')),
  active     boolean not null default true,
  created_at timestamptz not null default now()
);

-- Which clients each account manager / analyst handles (super admins see all).
create table if not exists staff_assignments (
  user_id   uuid not null references agency_staff(user_id) on delete cascade,
  client_id uuid not null references clients(id) on delete cascade,
  primary key (user_id, client_id)
);

-- ---------------------------------------------------------------- client side
alter table clients add column if not exists portal_status text not null default 'invited'
  check (portal_status in ('invited','active','suspended'));
-- Clients that already have portal users keep their access after this migration.
update clients c set portal_status = 'active'
  where c.portal_status = 'invited' and exists (select 1 from portal_users pu where pu.client_id = c.id);

create table if not exists client_locations (
  id        bigint generated always as identity primary key,
  client_id uuid not null references clients(id) on delete cascade,
  slug      text not null,
  name      text not null,
  unique (client_id, slug)
);

-- portal_users (from schema.sql) becomes the membership table: one row per person per client.
alter table portal_users drop constraint if exists portal_users_pkey;
alter table portal_users add column if not exists role text not null default 'viewer'
  check (role in ('owner','approver','viewer','reports'));
alter table portal_users add column if not exists location_ids bigint[];          -- null = all locations
alter table portal_users add column if not exists can_see_money boolean not null default true;
alter table portal_users add column if not exists expires_at timestamptz;          -- e.g. accountant access
alter table portal_users add column if not exists invited_by uuid references auth.users(id);
alter table portal_users add column if not exists created_at timestamptz not null default now();
alter table portal_users add primary key (user_id, client_id);

-- Pending invites (the auth invite email is sent server-side; this tracks role/scope until accepted).
create table if not exists portal_invites (
  id           bigint generated always as identity primary key,
  client_id    uuid not null references clients(id) on delete cascade,
  email        text not null,
  role         text not null check (role in ('owner','approver','viewer','reports')),
  location_ids bigint[],
  can_see_money boolean not null default true,
  expires_access_at timestamptz,
  invited_by   uuid not null references auth.users(id),
  created_at   timestamptz not null default now(),
  link_expires_at timestamptz not null default now() + interval '7 days',
  accepted_at  timestamptz,
  revoked_at   timestamptz
);

-- Per-client security policy (set by the agency; owners can tighten, not loosen).
create table if not exists client_security_policy (
  client_id            uuid primary key references clients(id) on delete cascade,
  require_mfa_roles    text[] not null default '{owner,approver}',
  session_hours        int not null default 12,
  allowed_email_domains text[],                      -- null = any domain (agency approves others)
  invite_link_days     int not null default 7,
  client_can_approve   boolean not null default true
);

create table if not exists notification_prefs (
  user_id   uuid not null references auth.users(id) on delete cascade,
  client_id uuid not null references clients(id) on delete cascade,
  daily_whatsapp boolean not null default true,
  weekly_email   boolean not null default true,
  monthly_email  boolean not null default true,
  approvals      boolean not null default true,
  requests       boolean not null default true,
  monitoring     boolean not null default false,
  recap_hour     int not null default 8 check (recap_hour between 5 and 11),
  primary key (user_id, client_id)
);

create table if not exists change_requests (
  id         bigint generated always as identity primary key,
  client_id  uuid not null references clients(id) on delete cascade,
  created_by uuid not null references auth.users(id),
  kind       text not null check (kind in ('promo','pause','budget','location','other')),
  details    text not null,
  status     text not null default 'received' check (status in ('received','in_progress','done','declined')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists satisfaction_scores (
  client_id uuid not null references clients(id) on delete cascade,
  user_id   uuid not null references auth.users(id) on delete cascade,
  month     date not null,
  score     int not null check (score between 1 and 5),
  comment   text,
  primary key (client_id, user_id, month)
);

-- Every access-related event (sign-ins, invites, role changes, approvals, view-as-client, exports).
create table if not exists access_audit (
  id         bigint generated always as identity primary key,
  at         timestamptz not null default now(),
  actor_id   uuid references auth.users(id),
  client_id  uuid references clients(id) on delete cascade,
  action     text not null,
  target     text,
  detail     jsonb,
  ip         inet,
  user_agent text
);

-- ---------------------------------------------------------------- helper functions (SECURITY DEFINER)
create or replace function public.is_staff(roles text[] default '{super_admin,account_manager,analyst}')
returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from agency_staff s where s.user_id = auth.uid() and s.active and s.role = any(roles));
$$;

-- True if the signed-in user may read this client's portal data.
create or replace function public.has_client_access(cid uuid)
returns boolean language sql stable security definer set search_path = public as $$
  select
    exists (select 1 from portal_users pu join clients c on c.id = pu.client_id
            where pu.user_id = auth.uid() and pu.client_id = cid
              and (pu.expires_at is null or pu.expires_at > now())
              and c.portal_status = 'active')
    or public.is_staff('{super_admin}')
    or exists (select 1 from staff_assignments a join agency_staff s on s.user_id = a.user_id
               where a.user_id = auth.uid() and a.client_id = cid and s.active);
$$;

create or replace function public.client_role(cid uuid)
returns text language sql stable security definer set search_path = public as $$
  select pu.role from portal_users pu join clients c on c.id = pu.client_id
   where pu.user_id = auth.uid() and pu.client_id = cid
     and (pu.expires_at is null or pu.expires_at > now())
     and c.portal_status = 'active';
$$;

-- Money and location limits are enforced here, in the database, not only on screen.
create or replace function public.is_staff_for(cid uuid)
returns boolean language sql stable security definer set search_path = public as $$
  select public.is_staff('{super_admin}')
    or exists (select 1 from staff_assignments a join agency_staff s on s.user_id = a.user_id
               where a.user_id = auth.uid() and a.client_id = cid and s.active);
$$;

-- False for portal members whose access hides money (spend, revenue, budgets, forecasts).
create or replace function public.can_see_money(cid uuid)
returns boolean language sql stable security definer set search_path = public as $$
  select public.is_staff_for(cid)
    or exists (select 1 from portal_users pu join clients c on c.id = pu.client_id
               where pu.user_id = auth.uid() and pu.client_id = cid and pu.can_see_money
                 and (pu.expires_at is null or pu.expires_at > now()) and c.portal_status = 'active');
$$;

-- True if the row's location is visible to the user (members limited to some locations see only those).
create or replace function public.location_ok(cid uuid, loc bigint)
returns boolean language sql stable security definer set search_path = public as $$
  select public.is_staff_for(cid)
    or exists (select 1 from portal_users pu
               where pu.user_id = auth.uid() and pu.client_id = cid
                 and (pu.location_ids is null or (loc is not null and loc = any(pu.location_ids))));
$$;

-- Metrics carry the location of their campaign (null = not tied to one location; hidden from location-limited members).
alter table daily_metrics    add column if not exists location_id bigint references client_locations(id);
alter table ad_daily_metrics add column if not exists location_id bigint references client_locations(id);
alter table leads            add column if not exists location_id bigint references client_locations(id);

-- ---------------------------------------------------------------- RLS: replace schema.sql portal policies
drop policy if exists portal_read_client     on clients;
drop policy if exists portal_read_metrics    on daily_metrics;
drop policy if exists portal_read_ad_metrics on ad_daily_metrics;
drop policy if exists portal_read_ads        on ads;
drop policy if exists portal_read_ad_stats   on ad_period_stats;
drop policy if exists portal_read_forecasts  on forecasts;
drop policy if exists portal_read_actions    on action_log;
drop policy if exists portal_read_approvals  on approvals;
drop policy if exists portal_read_self       on portal_users;
drop policy if exists portal_read_alerts     on alerts;
drop policy if exists portal_read_concierge  on concierge_messages;

create policy portal_read_client    on clients            for select using (public.has_client_access(id));
-- Raw metric tables have NO portal policy: the portal reads them only through the views below, which hide money
-- columns for members without money access and filter by location.
revoke select on daily_metrics, ad_daily_metrics from anon, authenticated;
create policy portal_read_ads       on ads                for select using (public.has_client_access(client_id));
create policy portal_read_ad_stats  on ad_period_stats    for select using (public.has_client_access(client_id));
create policy portal_read_forecasts on forecasts          for select using (public.has_client_access(client_id) and public.can_see_money(client_id));
create policy portal_read_actions   on action_log         for select using (public.has_client_access(client_id) and client_summary is not null);
create policy portal_read_approvals on approvals          for select using (public.has_client_access(client_id) and public.can_see_money(client_id));
create policy portal_read_alerts    on alerts             for select using (client_visible and public.has_client_access(client_id));
create policy portal_read_concierge on concierge_messages for select using (kind <> 'draft' and public.has_client_access(client_id));

-- Members see the people of their own client; owners and staff manage them (writes go through the server API).
create policy portal_members_read on portal_users for select
  using (user_id = auth.uid() or public.has_client_access(client_id));

alter table agency_staff           enable row level security;
alter table staff_assignments      enable row level security;
alter table client_locations       enable row level security;
alter table portal_invites         enable row level security;
alter table client_security_policy enable row level security;
alter table notification_prefs     enable row level security;
alter table change_requests        enable row level security;
alter table satisfaction_scores    enable row level security;
alter table access_audit           enable row level security;

create policy staff_read_self on agency_staff for select using (user_id = auth.uid() or public.is_staff());
create policy locations_read on client_locations for select using (public.has_client_access(client_id));
create policy invites_read on portal_invites for select
  using (public.is_staff() or public.client_role(client_id) = 'owner');
create policy policy_read on client_security_policy for select using (public.has_client_access(client_id));
create policy prefs_own on notification_prefs for all using (user_id = auth.uid()) with check (user_id = auth.uid());
create policy requests_read on change_requests for select using (public.has_client_access(client_id));
create policy requests_create on change_requests for insert
  with check (created_by = auth.uid() and public.client_role(client_id) in ('owner','approver','viewer'));
create policy csat_own on satisfaction_scores for all using (user_id = auth.uid()) with check (user_id = auth.uid() and public.has_client_access(client_id));
create policy audit_read on access_audit for select
  using (public.is_staff() or public.client_role(client_id) = 'owner');
-- No insert/update/delete policies on staff, invites, policies or audit: only the server (service role) writes them.

-- ---------------------------------------------------------------- portal views (money + location enforced)
-- These views run with the owner's rights (they read the raw tables) and apply the access rules themselves.
create or replace view public.portal_daily_metrics with (security_barrier = true) as
  select m.client_id, m.date, m.platform, m.campaign_id, m.campaign_name, m.location_id,
         case when public.can_see_money(m.client_id) then m.spend_usd end      as spend_usd,
         m.impressions, m.clicks, m.conversions,
         case when public.can_see_money(m.client_id) then m.conv_value_usd end as conv_value_usd
    from daily_metrics m
   where public.has_client_access(m.client_id) and public.location_ok(m.client_id, m.location_id);

create or replace view public.portal_ad_daily_metrics with (security_barrier = true) as
  select m.client_id, m.date, m.platform, m.campaign_id, m.ad_id, m.location_id,
         case when public.can_see_money(m.client_id) then m.spend_usd end      as spend_usd,
         m.impressions, m.clicks, m.conversions,
         case when public.can_see_money(m.client_id) then m.conv_value_usd end as conv_value_usd,
         m.video_views
    from ad_daily_metrics m
   where public.has_client_access(m.client_id) and public.location_ok(m.client_id, m.location_id);

revoke all on public.portal_daily_metrics, public.portal_ad_daily_metrics from anon;
grant select on public.portal_daily_metrics, public.portal_ad_daily_metrics to authenticated;

-- AI token use: staff only.
drop policy if exists usage_staff_read on llm_usage;
create policy usage_staff_read on llm_usage for select using (public.is_staff('{super_admin,account_manager}'));
create or replace view public.llm_usage_monthly with (security_barrier = true) as
  select date_trunc('month', at)::date as month, component, task, model,
         count(*) as calls, sum(input_tokens) as input_tokens, sum(output_tokens) as output_tokens,
         sum(cache_read_input_tokens) as cache_read_tokens, sum(cost_usd) as cost_usd
    from llm_usage
   where public.is_staff('{super_admin,account_manager}')
   group by 1, 2, 3, 4;
revoke all on public.llm_usage_monthly from anon;
grant select on public.llm_usage_monthly to authenticated;

-- ---------------------------------------------------------------- Ads page: every ad + totals for any period
-- All of the client's ads (active, paused, scheduled, in review), each with its results for [d_from, d_to],
-- read through portal_ad_daily_metrics so money and location rules still apply. Paged with lim/off;
-- total_count = number of ads for the "Load more" button. Members limited to some locations see only ads
-- that have results in their locations.
create or replace function public.portal_ad_summary(cid uuid, d_from date, d_to date,
                                                    lim int default 25, off int default 0, q text default null)
returns table (platform text, ad_id text, name text, ad_type text, status text, thumbnail_url text, team_note text,
               spend_usd numeric, impressions bigint, clicks bigint, conversions numeric, conv_value_usd numeric,
               video_views bigint, total_count bigint)
language sql stable security invoker set search_path = public as $$
  select a.platform, a.ad_id, a.name, a.ad_type, a.status, a.thumbnail_url, a.team_note,
         sum(m.spend_usd), coalesce(sum(m.impressions), 0)::bigint, coalesce(sum(m.clicks), 0)::bigint,
         coalesce(sum(m.conversions), 0), sum(m.conv_value_usd), sum(m.video_views)::bigint,
         count(*) over ()
    from ads a
    left join portal_ad_daily_metrics m
      on m.client_id = a.client_id and m.platform = a.platform and m.ad_id = a.ad_id
     and m.date between d_from and d_to
   where a.client_id = cid and public.has_client_access(cid)
     and (q is null or a.name ilike '%' || q || '%')
   group by a.platform, a.ad_id, a.name, a.ad_type, a.status, a.thumbnail_url, a.team_note
  having public.location_ok(cid, null) or count(m.ad_id) > 0
   order by coalesce(sum(m.conversions), 0) desc, coalesce(sum(m.impressions), 0) desc, a.name
   limit greatest(least(lim, 100), 1) offset greatest(off, 0);
$$;
revoke all on function public.portal_ad_summary(uuid, date, date, int, int, text) from anon;
grant execute on function public.portal_ad_summary(uuid, date, date, int, int, text) to authenticated;

-- ---------------------------------------------------------------- leads, tests and ad versions (portal)
-- Leads only through the view: job value hidden without money access, location rules applied.
revoke select on leads from anon, authenticated;
create or replace view public.portal_leads with (security_barrier = true) as
  select l.id, l.client_id, l.created_at, l.channel, l.tracked_source, l.campaign_id, l.area, l.crm_status,
         case when public.can_see_money(l.client_id) then l.job_value_usd end as job_value_usd,
         l.heard_about, l.heard_about_other, l.display_name, l.location_id
    from leads l
   where public.has_client_access(l.client_id) and public.location_ok(l.client_id, l.location_id);
revoke all on public.portal_leads from anon;
grant select on public.portal_leads to authenticated;

drop policy if exists portal_read_experiments on experiments;
create policy portal_read_experiments on experiments for select using (client_visible and public.has_client_access(client_id));
drop policy if exists portal_read_ad_versions on ad_versions;
create policy portal_read_ad_versions on ad_versions for select using (public.has_client_access(client_id));
