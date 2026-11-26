#!/usr/bin/env python3
"""Intraday guard: hourly, rule-based checks of every client (no AI, no tokens).

n8n workflow 14 runs every 60 minutes (30 for large clients). It asks each ad platform for today's numbers and the
account status, stores them in Supabase `intraday_status` (one row per client and platform), then calls
`POST /guard` on the concierge service, which runs `evaluate()` below for every client and:
  - raises the alerts through the normal router (workflow 9 deduplicates repeats while an alert is open), and
  - returns the actions n8n must execute now (pause every campaign of a client whose monthly cap was reached).

Rules (thresholds from playbooks/alerts.md):
  AL-02 P1  month-to-date spend incl. today ≥ 100% of the hard cap → pause all campaigns on every platform
            (if today's pace will reach the cap before midnight: AL-02 warning, no pause; the manager decides)
  AL-01 P2  month-to-date spend ≥ 90% of the cap
  AL-03 P1  today's spend > 150% of the daily budget, or > 2x the 7-day daily average
  AL-09 P1  account not active (suspended, under review, disabled)
  AL-10 P1  billing problem (payment declined, no funds, spending limit near)
  AL-11 P2  ≥ 1 disapproved ad (P1 when the platform has no active ad left)
  AL-12 P2  ≥ 1 campaign with 0 impressions in the last 6 hours inside its schedule
  AL-07 P1  tracking health check failed (pixel / CAPI / Events API)
  AL-23 P2  (internal) the platform's intraday data is older than 2 hours: the guard can't see that account

  python3 tools/intraday_guard.py demo        # example evaluation, no network
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

ACTIVE_STATUSES = {"active", "enabled", "ok"}
CAP_WARN = 0.90
DAILY_BUDGET_MULT = 1.5
AVG_MULT = 2.0
STALE_AFTER = timedelta(hours=2)
NAMES = {"google": "Google Ads", "meta": "Meta Ads", "tiktok": "TikTok Ads"}


def _f(v) -> float:
    try:
        return float(v or 0)
    except (TypeError, ValueError):
        return 0.0


def evaluate(client: Dict, statuses: List[Dict], mtd_before_today: float, avg_7d: Optional[Dict[str, float]] = None,
             now: Optional[datetime] = None, day_fraction: Optional[float] = None) -> Dict:
    """Pure rules. `statuses` = intraday_status rows of this client; `mtd_before_today` = spend from the 1st to yesterday
    (daily_metrics); `avg_7d` = {platform: average daily spend}; `day_fraction` = share of the client's day elapsed (0-1).
    Returns {"alerts": [kwargs for send_alert.build_alert], "actions": [{"platform", "action": "pause_all"}]}."""
    now = now or datetime.now(timezone.utc)
    avg_7d = avg_7d or {}
    alerts: List[Dict] = []
    actions: List[Dict] = []
    slug = client["slug"]

    def alert(code, platform="multi", **kw):
        kw.setdefault("source_agent", "intraday-guard")
        alerts.append({"code": code, "client": slug, "platform": platform, **kw})

    fresh = []
    for s in statuses:
        checked = s.get("checked_at")
        if isinstance(checked, str):
            checked = datetime.fromisoformat(checked.replace("Z", "+00:00"))
        if checked is None or now - checked > STALE_AFTER:
            alert("AL-23", s["platform"], evidence=f"{NAMES.get(s['platform'], s['platform'])} intraday data is older than 2 hours; "
                  "spend, status and approvals for this account are not being checked",
                  suggested_action="Check workflow 14 and the platform connection")
            continue
        fresh.append(s)

    # ---- monthly cap (all platforms together)
    cap = _f(client.get("monthly_cap_usd"))
    today = sum(_f(s.get("spend_today")) for s in fresh)
    total = _f(mtd_before_today) + today
    if cap > 0:
        if total >= cap:
            platforms = sorted({s["platform"] for s in statuses})
            alert("AL-02", metric="mtd_spend", value=f"{total:,.2f}", threshold=f"cap {cap:,.2f}",
                  evidence=f"Month-to-date spend ${total:,.2f} reached the ${cap:,.0f} cap",
                  action_taken="Pausing every campaign now (intraday guard)",
                  suggested_action="Review with the client before turning anything back on")
            actions += [{"client": slug, "platform": p, "action": "pause_all", "reason": "monthly cap reached"} for p in platforms]
        else:
            if day_fraction and 0.05 < day_fraction < 1 and today > 0:
                projected_total = _f(mtd_before_today) + today / day_fraction
                if projected_total >= cap:
                    alert("AL-02", campaign="pace-forecast", metric="projected_mtd_spend", value=f"{projected_total:,.2f}", threshold=f"cap {cap:,.2f}",
                          evidence=f"At today's pace the cap of ${cap:,.0f} is reached before midnight "
                                   f"(now ${total:,.2f}, projected ${projected_total:,.2f})",
                          action_taken="none yet: campaigns pause automatically at 100%",
                          suggested_action="Lower today's budgets or approve the pause now")
            if total >= cap * CAP_WARN:
                alert("AL-01", metric="mtd_spend", value=f"{total:,.2f}", threshold=f"90% of {cap:,.0f}",
                      evidence=f"Month-to-date spend is {total / cap:.0%} of the cap")

    # ---- per platform
    for s in fresh:
        p, name = s["platform"], NAMES.get(s["platform"], s["platform"])
        spend = _f(s.get("spend_today"))
        budget = _f(s.get("daily_budget"))
        avg = _f(avg_7d.get(p))
        if budget and spend > budget * DAILY_BUDGET_MULT:
            alert("AL-03", p, metric="spend_today", value=f"{spend:,.2f}", threshold=f"150% of daily budget {budget:,.2f}",
                  evidence=f"{name} spent ${spend:,.2f} today vs a ${budget:,.2f} daily budget")
        elif avg and spend > avg * AVG_MULT:
            alert("AL-03", p, metric="spend_today", value=f"{spend:,.2f}", threshold=f"2x 7-day average {avg:,.2f}",
                  evidence=f"{name} spent ${spend:,.2f} today vs a ${avg:,.2f} daily average")
        status = (s.get("account_status") or "active").lower()
        if status not in ACTIVE_STATUSES:
            alert("AL-09", p, evidence=f"{name} account status: {status}",
                  suggested_action="Open the platform's account quality page and follow the steps")
        if s.get("billing_ok") is False:
            alert("AL-10", p, evidence=f"{name} billing: {s.get('billing_note') or 'payment problem'}",
                  suggested_action="Ask the client to update the payment method")
        dis = int(_f(s.get("disapproved_ads")))
        if dis:
            no_active = s.get("active_ads") is not None and int(_f(s.get("active_ads"))) == 0
            alert("AL-11", p, severity="P1" if no_active else "P2", metric="disapproved_ads", value=str(dis),
                  evidence=f"{dis} disapproved ad(s) on {name}" + ("; no active ad left" if no_active else ""))
        nd = int(_f(s.get("campaigns_no_delivery_6h")))
        if nd:
            alert("AL-12", p, metric="campaigns_no_delivery_6h", value=str(nd),
                  evidence=f"{nd} {name} campaign(s) with 0 impressions in the last 6 hours inside their schedule")
        if s.get("tracking_ok") is False:
            alert("AL-07", p, evidence=f"{name} tracking check failed: {s.get('tracking_note') or 'events not received'}")
    return {"alerts": alerts, "actions": actions}


# ------------------------------------------------------------------ run for every client (used by POST /guard)
def run_all(db, now: Optional[datetime] = None) -> Dict:
    """`db` = snapshot._DB (Supabase). Returns {"checked": n, "alerts": [...], "actions": [...]}."""
    from zoneinfo import ZoneInfo
    now = now or datetime.now(timezone.utc)
    clients = db.select("clients", {"select": "id,slug,name,monthly_cap_usd,timezone", "active": "eq.true",
                                    "slug": "neq.astoundz"})
    out = {"checked": 0, "alerts": [], "actions": []}
    for c in clients:
        local = now.astimezone(ZoneInfo(c.get("timezone") or "America/Chicago"))
        today = local.date()
        statuses = db.select("intraday_status", {"select": "*", "client_id": f"eq.{c['id']}"})
        if not statuses:
            continue
        first = today.replace(day=1)
        rows = db.select("daily_metrics", {"select": "date,platform,spend_usd", "client_id": f"eq.{c['id']}",
                                           "and": f"(date.gte.{min(first, today - timedelta(days=7)).isoformat()},date.lt.{today.isoformat()})"})
        mtd = sum(_f(r["spend_usd"]) for r in rows if str(r["date"]) >= first.isoformat())
        week = [r for r in rows if str(r["date"]) >= (today - timedelta(days=7)).isoformat()]
        avg: Dict[str, float] = {}
        for p in NAMES:
            pr = [r for r in week if r["platform"] == p]
            days = len({str(r["date"]) for r in pr})
            if days:
                avg[p] = sum(_f(r["spend_usd"]) for r in pr) / days
        frac = (local.hour * 60 + local.minute) / 1440
        res = evaluate(c, statuses, mtd, avg, now=now, day_fraction=frac)
        out["checked"] += 1
        out["alerts"] += res["alerts"]
        out["actions"] += res["actions"]
    return out


def demo() -> Dict:
    now = datetime(2026, 11, 26, 20, 0, tzinfo=timezone.utc)
    client = {"slug": "acme-roofing", "monthly_cap_usd": 15000}
    statuses = [
        {"platform": "google", "checked_at": now.isoformat(), "spend_today": 690, "daily_budget": 300, "account_status": "active",
         "billing_ok": True, "disapproved_ads": 0, "active_ads": 12, "campaigns_no_delivery_6h": 0, "tracking_ok": True},
        {"platform": "meta", "checked_at": now.isoformat(), "spend_today": 120, "daily_budget": 180, "account_status": "active",
         "billing_ok": False, "billing_note": "card declined", "disapproved_ads": 2, "active_ads": 6, "campaigns_no_delivery_6h": 1},
    ]
    return evaluate(client, statuses, mtd_before_today=13900, avg_7d={"google": 280, "meta": 160}, now=now, day_fraction=0.58)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "demo":
        print(json.dumps(demo(), indent=2))
    else:
        print(__doc__)
