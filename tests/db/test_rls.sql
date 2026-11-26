-- Access-control tests for the client portal. Run after supabase_shim.sql, schema.sql and portal_auth.sql.
-- Any failed check raises an exception (psql -v ON_ERROR_STOP=1 makes the run fail).
\set ON_ERROR_STOP 1

-- ---------------------------------------------------------------- fixtures (as the database owner)
insert into auth.users values
  ('00000000-0000-0000-0000-0000000000a1', 'owner@a.com'),
  ('00000000-0000-0000-0000-0000000000a2', 'nomoney@a.com'),
  ('00000000-0000-0000-0000-0000000000a3', 'katy@a.com'),
  ('00000000-0000-0000-0000-0000000000b1', 'owner@b.com'),
  ('00000000-0000-0000-0000-0000000000c1', 'manager@agency.com');
insert into clients (id, slug, name, monthly_cap_usd, portal_status) values
  ('10000000-0000-0000-0000-00000000000a', 'client-a', 'Client A', 15000, 'active'),
  ('10000000-0000-0000-0000-00000000000b', 'client-b', 'Client B', 9000, 'active');
insert into client_locations (client_id, slug, name) values
  ('10000000-0000-0000-0000-00000000000a', 'katy', 'Katy'),
  ('10000000-0000-0000-0000-00000000000a', 'spring', 'Spring');
insert into portal_users (user_id, client_id, role, can_see_money, location_ids) values
  ('00000000-0000-0000-0000-0000000000a1', '10000000-0000-0000-0000-00000000000a', 'owner', true, null),
  ('00000000-0000-0000-0000-0000000000a2', '10000000-0000-0000-0000-00000000000a', 'viewer', false, null),
  ('00000000-0000-0000-0000-0000000000a3', '10000000-0000-0000-0000-00000000000a', 'viewer', true,
     array[(select id from client_locations where slug = 'katy')]),
  ('00000000-0000-0000-0000-0000000000b1', '10000000-0000-0000-0000-00000000000b', 'owner', true, null);
insert into agency_staff (user_id, name, role) values ('00000000-0000-0000-0000-0000000000c1', 'Jessica', 'account_manager');
insert into staff_assignments values ('00000000-0000-0000-0000-0000000000c1', '10000000-0000-0000-0000-00000000000a');
insert into daily_metrics (client_id, date, platform, campaign_id, spend_usd, impressions, clicks, conversions, location_id) values
  ('10000000-0000-0000-0000-00000000000a', '2026-11-25', 'google', 'katy-1',   300, 9000, 400, 10, (select id from client_locations where slug = 'katy')),
  ('10000000-0000-0000-0000-00000000000a', '2026-11-25', 'google', 'spring-1', 200, 6000, 250,  6, (select id from client_locations where slug = 'spring')),
  ('10000000-0000-0000-0000-00000000000b', '2026-11-25', 'meta',   'b-1',      999, 1000,  10,  1, null);
insert into ad_daily_metrics (client_id, date, platform, campaign_id, ad_id, spend_usd, impressions, clicks, conversions) values
  ('10000000-0000-0000-0000-00000000000a', '2026-11-25', 'google', 'katy-1', 'ad1', 300, 9000, 400, 10);
insert into ads (client_id, platform, ad_id, campaign_id, name, ad_type, status) values
  ('10000000-0000-0000-0000-00000000000a', 'google', 'ad1', 'katy-1', 'Roof repair Katy', 'Search ad', 'active'),
  ('10000000-0000-0000-0000-00000000000a', 'meta', 'ad2', 'promo', 'Holiday offer', 'Image', 'scheduled'),
  ('10000000-0000-0000-0000-00000000000b', 'meta', 'adb', 'b-1', 'Other client ad', 'Image', 'active');
insert into leads (client_id, channel, tracked_source, area, crm_status, job_value_usd, heard_about, display_name, location_id) values
  ('10000000-0000-0000-0000-00000000000a', 'call', 'google', 'Katy', 'won', 11400, 'friend_family', 'Linda P.', (select id from client_locations where slug = 'katy')),
  ('10000000-0000-0000-0000-00000000000a', 'form', 'meta', 'Spring', 'new', null, 'facebook_instagram', 'Tom R.', (select id from client_locations where slug = 'spring'));
insert into experiments (client_id, name, hypothesis, metric, started_on, client_visible) values
  ('10000000-0000-0000-0000-00000000000a', 'Financing headline', 'If we mention financing, cost per lead drops', 'cost per lead', '2026-11-10', true),
  ('10000000-0000-0000-0000-00000000000a', 'Internal bid test', 'Internal only', 'cpc', '2026-11-10', false);
insert into ad_versions values ('10000000-0000-0000-0000-00000000000a', 'google', 'ad1', 1, '2026-11-02', 'New headline', 'Test financing angle', null);
insert into forecasts (client_id, run_date, plan_usd, projected_usd, deviation_pct, status)
  values ('10000000-0000-0000-0000-00000000000a', '2026-11-25', 15000, 14000, -6.7, 'ok');
insert into llm_usage (component, task, model, input_tokens, output_tokens) values ('concierge', 'report', 'claude-sonnet-5-5', 3000, 400);

create or replace function pg_temp.as_user(uid text) returns void language plpgsql as $$
begin perform set_config('request.jwt.claim.sub', uid, false); end $$;
create or replace function pg_temp.check(ok boolean, what text) returns void language plpgsql as $$
begin if not ok then raise exception 'RLS TEST FAILED: %', what; end if; raise notice 'ok: %', what; end $$;

-- ---------------------------------------------------------------- checks (as a signed-in portal user)
set role authenticated;

select pg_temp.as_user('00000000-0000-0000-0000-0000000000a1');
select pg_temp.check((select count(*) from portal_daily_metrics) = 2, 'owner sees both locations of own client');
select pg_temp.check((select sum(spend_usd) from portal_daily_metrics) = 500, 'owner sees spend');
select pg_temp.check(not exists (select 1 from portal_daily_metrics where client_id = '10000000-0000-0000-0000-00000000000b'), 'owner never sees another client');
select pg_temp.check((select count(*) from clients) = 1, 'owner sees only own client row');
select pg_temp.check((select count(*) from portal_ad_daily_metrics) = 1, 'owner sees ad metrics');
select pg_temp.check((select count(*) from llm_usage) = 0, 'clients never see AI usage');

select pg_temp.check((select count(*) from portal_ad_summary('10000000-0000-0000-0000-00000000000a', '2026-11-01', '2026-11-30')) = 2,
  'ads page lists every ad, including ones with no results yet');
select pg_temp.check((select spend_usd from portal_ad_summary('10000000-0000-0000-0000-00000000000a', '2026-11-01', '2026-11-30') where ad_id = 'ad1') = 300,
  'ads page sums the period');
select pg_temp.check((select count(*) from portal_ad_summary('10000000-0000-0000-0000-00000000000b', '2026-11-01', '2026-11-30')) = 0,
  'ads page never lists another client''s ads');
select pg_temp.check((select max(total_count) from portal_ad_summary('10000000-0000-0000-0000-00000000000a', '2026-11-01', '2026-11-30', 1, 0)) = 2,
  'ads page paging reports the total');

select pg_temp.check((select count(*) from portal_leads) = 2, 'owner sees own leads');
select pg_temp.check((select sum(job_value_usd) from portal_leads) = 11400, 'owner sees job value');
select pg_temp.check((select count(*) from experiments) = 1, 'portal shows only client-visible tests');
select pg_temp.check((select count(*) from ad_versions) = 1, 'owner sees ad version history');

do $$ begin
  perform 1 from leads;
  raise exception 'RLS TEST FAILED: raw leads should not be readable by portal users';
exception when insufficient_privilege then raise notice 'ok: raw leads table is not readable';
end $$;

do $$ begin
  perform 1 from daily_metrics;
  raise exception 'RLS TEST FAILED: raw daily_metrics should not be readable by portal users';
exception when insufficient_privilege then raise notice 'ok: raw metrics table is not readable';
end $$;

select pg_temp.as_user('00000000-0000-0000-0000-0000000000a2');
select pg_temp.check((select count(*) from portal_daily_metrics) = 2, 'no-money viewer still sees results');
select pg_temp.check((select count(*) from portal_daily_metrics where spend_usd is not null) = 0, 'no-money viewer never sees spend');
select pg_temp.check((select count(*) from portal_ad_daily_metrics where spend_usd is not null) = 0, 'no-money viewer never sees ad spend');
select pg_temp.check((select count(*) from forecasts) = 0, 'no-money viewer never sees forecasts');
select pg_temp.check((select count(*) from portal_leads where job_value_usd is not null) = 0, 'no-money viewer never sees job values');
select pg_temp.check((select count(*) from portal_ad_summary('10000000-0000-0000-0000-00000000000a', '2026-11-01', '2026-11-30') where spend_usd is not null) = 0,
  'no-money viewer sees no spend on the ads page');

select pg_temp.as_user('00000000-0000-0000-0000-0000000000a3');
select pg_temp.check((select count(*) from portal_daily_metrics) = 1, 'location-limited member sees only Katy');
select pg_temp.check((select count(*) from portal_leads) = 1, 'location-limited member sees only Katy leads');
select pg_temp.check((select count(*) from portal_ad_daily_metrics) = 0, 'location-limited member does not see rows without a location');
select pg_temp.check((select count(*) from portal_ad_summary('10000000-0000-0000-0000-00000000000a', '2026-11-01', '2026-11-30')) = 0,
  'location-limited member sees only ads with results in their locations');

select pg_temp.as_user('00000000-0000-0000-0000-0000000000c1');
select pg_temp.check((select count(*) from portal_daily_metrics) = 2, 'assigned manager sees the client');
select pg_temp.check((select count(*) from portal_daily_metrics where spend_usd is not null) = 2, 'manager sees money');
select pg_temp.check((select count(*) from llm_usage) = 1, 'account manager sees AI usage');

select pg_temp.as_user('');
select pg_temp.check((select count(*) from portal_daily_metrics) = 0, 'signed-out user sees nothing');
select pg_temp.check((select count(*) from portal_leads) + (select count(*) from experiments) = 0, 'signed-out user sees no leads or tests');

reset role;
update clients set portal_status = 'suspended' where slug = 'client-a';
set role authenticated;
select pg_temp.as_user('00000000-0000-0000-0000-0000000000a1');
select pg_temp.check((select count(*) from portal_daily_metrics) = 0, 'suspended client loses access');
reset role;
\echo 'ALL RLS TESTS PASSED'
