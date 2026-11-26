#!/usr/bin/env python3
"""Daily client snapshot: one compact, shared view of each client's numbers, built once a day from Supabase
`daily_metrics` (synced by n8n workflow 5). Agents read this instead of querying the ad platforms, so the same
data is fetched once and reused by every agent, the daily check and the client assistant.

The snapshot also carries rule-based signals (pacing, swings, spend without conversions, tracking gaps, cost
above target). Signals are hints for the daily analyst, not decisions: the analyst still reviews every client.

Usage:
  python3 tools/snapshot.py build [--date YYYY-MM-DD] [--client SLUG]   # compute and store (needs SUPABASE_*)
  python3 tools/snapshot.py show  [--date YYYY-MM-DD] [--client SLUG | --all] [--json]
  python3 tools/snapshot.py period --client SLUG --from YYYY-MM-DD --to YYYY-MM-DD   # report numbers (vs previous period)
  python3 tools/snapshot.py check [--date YYYY-MM-DD]                    # exit 1 if any client has no snapshot
  python3 tools/snapshot.py demo                                          # example output, no network

`--date` is the data day (default: yesterday in America/Chicago). Stdlib only.
"""
import argparse
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None  # type: ignore

PLATFORMS = ("google", "meta", "tiktok")
NAMES = {"google": "Google Ads", "meta": "Meta Ads", "tiktok": "TikTok Ads"}

# Signal thresholds (keep in sync with playbooks/governance.md)
PACE_TOLERANCE = 0.10        # projected month spend outside ±10% of plan
CAP_WARNING = 0.90           # month-to-date spend ≥ 90% of the hard cap
SWING = 0.30                 # change vs. 7-day daily average
MIN_SPEND_FOR_SWING = 20.0   # ignore swings on tiny spend
MIN_CONV_FOR_RATE = 3.0      # 7-day avg conversions/day needed before judging CPA or conversion swings
CPA_OVER_TARGET = 1.30       # 7-day CPA ≥ 130% of target
NO_CONV_MIN_SPEND = 50.0     # spend with zero conversions worth flagging


def _num(v) -> float:
    try:
        return float(v or 0)
    except (TypeError, ValueError):
        return 0.0


def kpis(rows: List[Dict], days: int = 1) -> Dict:
    """Totals for rows; with days > 1 the volume fields are daily averages. Ratios are computed from totals.
    Pass days=0 to average over the number of distinct dates that have data (new clients, paused days)."""
    if days == 0:
        days = len({str(r["date"]) for r in rows}) or 1
    spend = sum(_num(r.get("spend_usd")) for r in rows)
    clicks = sum(_num(r.get("clicks")) for r in rows)
    impr = sum(_num(r.get("impressions")) for r in rows)
    conv = sum(_num(r.get("conversions")) for r in rows)
    value = sum(_num(r.get("conv_value_usd")) for r in rows)
    d = max(days, 1)
    return {
        "spend": round(spend / d, 2), "clicks": round(clicks / d, 1), "impressions": round(impr / d, 1),
        "conversions": round(conv / d, 2), "value": round(value / d, 2),
        "cpa": round(spend / conv, 2) if conv else None,
        "ctr_pct": round(clicks / impr * 100, 2) if impr else None,
        "roas": round(value / spend, 2) if spend and value else None,
    }


def _days_in_month(d: date) -> int:
    nxt = date(d.year + d.month // 12, d.month % 12 + 1, 1)
    return (nxt - timedelta(days=1)).day


def pacing(plan: Optional[float], mtd_spend: float, day: date) -> Optional[Dict]:
    """Month pacing used by the snapshot, the reports and the client assistant (one formula everywhere)."""
    if not plan:
        return None
    dim = _days_in_month(day)
    expected = plan * day.day / dim
    projected = mtd_spend / day.day * dim
    return {"plan": round(plan, 2), "expected_by_now": round(expected, 2), "projected_month": round(projected, 2),
            "projected_vs_plan_pct": round((projected / plan - 1) * 100, 1),
            "pace_pct": round(mtd_spend / expected * 100, 1) if expected else None}


def build_snapshot(client: Dict, day: date, rows: List[Dict], open_alerts: int = 0,
                   status: Optional[List[Dict]] = None) -> Dict:
    """`rows` = daily_metrics for at least the month of `day` and the 7 days before it (any extra is ignored).
    `status` = intraday_status rows (account status, billing, disapprovals, tracking) from the hourly guard."""
    rows = [r for r in rows if r.get("platform") in PLATFORMS]
    iso = day.isoformat()
    by_date = lambda d0, d1: [r for r in rows if d0 <= str(r["date"]) <= d1]  # noqa: E731
    y_rows = by_date(iso, iso)
    p_iso = (day - timedelta(days=1)).isoformat()
    prev_rows = by_date(p_iso, p_iso)
    w_rows = by_date((day - timedelta(days=7)).isoformat(), p_iso)  # 7 full days before `day`
    m_rows = by_date(day.replace(day=1).isoformat(), iso)

    platforms = {}
    for p in PLATFORMS:
        py = [r for r in y_rows if r["platform"] == p]
        pw = [r for r in w_rows if r["platform"] == p]
        pm = [r for r in m_rows if r["platform"] == p]
        if py or pw or pm:
            platforms[p] = {"yesterday": kpis(py), "avg_7d": kpis(pw, 0), "mtd": kpis(pm),
                            "days_with_data_7d": len({str(r["date"]) for r in pw}), "has_yesterday": bool(py)}

    plan = _num(client.get("monthly_plan_usd")) or None
    cap = _num(client.get("monthly_cap_usd")) or None
    mtd = kpis(m_rows)
    pace = pacing(plan, mtd["spend"], day)
    snap = {
        "client": client.get("slug") or client.get("name"),
        "name": client.get("name"),
        "date": iso,
        "targets": {"monthly_plan_usd": plan, "monthly_cap_usd": cap,
                    "target_cpa_usd": _num(client.get("target_cpa_usd")) or None,
                    "target_roas": _num(client.get("target_roas")) or None},
        "yesterday": kpis(y_rows), "previous_day": kpis(prev_rows), "avg_7d": kpis(w_rows, 0), "mtd": mtd,
        "pace": pace, "cap_used_pct": round(mtd["spend"] / cap * 100, 1) if cap else None,
        "platforms": platforms, "open_alerts": open_alerts,
        "account_status": {s["platform"]: {k: s.get(k) for k in ("account_status", "billing_ok", "billing_note", "disapproved_ads",
                                                                  "active_ads", "tracking_ok", "tracking_note", "checked_at")}
                           for s in (status or []) if s.get("platform") in PLATFORMS},
    }
    snap["signals"] = signals(snap)
    return snap


def _swing(cur: Optional[float], base: Optional[float]) -> Optional[float]:
    if cur is None or not base:
        return None
    return (cur - base) / base


def signals(s: Dict) -> List[Dict]:
    out: List[Dict] = []
    add = lambda sev, code, platform, detail: out.append(  # noqa: E731
        {"severity": sev, "code": code, "platform": platform, "detail": detail})
    t = s["targets"]

    if s.get("cap_used_pct") is not None and s["cap_used_pct"] >= CAP_WARNING * 100:
        add("urgent", "cap_near", "all", f"Month-to-date spend is {s['cap_used_pct']}% of the hard cap")
    pace = s.get("pace")
    if pace and abs(pace["projected_vs_plan_pct"]) > PACE_TOLERANCE * 100:
        direction = "over" if pace["projected_vs_plan_pct"] > 0 else "under"
        add("watch", f"pacing_{direction}", "all",
            f"Projected month spend ${pace['projected_month']:,.0f} vs plan ${pace['plan']:,.0f} "
            f"({pace['projected_vs_plan_pct']:+}%)")

    for p, d in s["platforms"].items():
        y, w = d["yesterday"], d["avg_7d"]
        if not d.get("has_yesterday", True) and d.get("days_with_data_7d", 0) >= 3:
            # No rows for yesterday after an active week: the sync failed or the account was disconnected/paused.
            # Comparing zeros would raise false swings, so flag the data gap and skip the rest for this platform.
            add("urgent", "data_missing", p, "No data synced for yesterday (sync failed, account disconnected or all campaigns paused)")
            continue
        if d.get("days_with_data_7d", 7) < 3:
            continue  # too little history to judge swings (new account or campaign)
        if y["spend"] >= NO_CONV_MIN_SPEND and y["conversions"] == 0:
            if w["conversions"] >= 1:
                add("urgent", "spend_no_conversions", p,
                    f"${y['spend']:,.2f} spent with 0 conversions (7-day avg {w['conversions']}/day)")
            if w["conversions"] >= MIN_CONV_FOR_RATE:
                add("urgent", "tracking_check", p, "Zero conversions after a steady week: check pixel/tag/events")
        if w["spend"] >= MIN_SPEND_FOR_SWING:
            sw = _swing(y["spend"], w["spend"])
            if sw is not None and abs(sw) > SWING:
                add("watch", "spend_swing", p, f"Spend {sw:+.0%} vs 7-day average (${y['spend']:,.2f} vs ${w['spend']:,.2f})")
        if w["conversions"] >= MIN_CONV_FOR_RATE:
            sw = _swing(y["conversions"], w["conversions"])
            if sw is not None and abs(sw) > SWING and y["conversions"] > 0:
                add("watch", "conversions_swing", p, f"Conversions {sw:+.0%} vs 7-day average")
            sw = _swing(y["cpa"], w["cpa"])
            if sw is not None and sw > SWING:
                add("watch", "cpa_swing", p, f"Cost per conversion {sw:+.0%} vs 7-day average (${y['cpa']} vs ${w['cpa']})")
        if w["clicks"] >= 50:
            sw = _swing(y["ctr_pct"], w["ctr_pct"])
            if sw is not None and sw < -SWING:
                add("watch", "ctr_drop", p, f"Click rate {sw:+.0%} vs 7-day average")
        if t.get("target_cpa_usd") and w["cpa"] and w["conversions"] >= 1 and w["cpa"] >= t["target_cpa_usd"] * CPA_OVER_TARGET:
            add("watch", "cpa_over_target", p, f"7-day cost per conversion ${w['cpa']} vs target ${t['target_cpa_usd']}")

    for p, st in (s.get("account_status") or {}).items():
        acc = (st.get("account_status") or "active").lower()
        if acc not in ("active", "enabled", "ok"):
            add("urgent", "account_status", p, f"Account status: {acc}")
        if st.get("billing_ok") is False:
            add("urgent", "billing", p, f"Billing problem: {st.get('billing_note') or 'payment issue'}")
        if st.get("tracking_ok") is False:
            add("urgent", "tracking_down", p, f"Tracking check failed: {st.get('tracking_note') or 'events not received'}")
        if st.get("disapproved_ads"):
            add("watch", "disapproved_ads", p, f"{st['disapproved_ads']} disapproved ad(s)")

    if s.get("open_alerts"):
        add("watch", "open_alerts", "all", f"{s['open_alerts']} alert(s) still open")
    order = {"urgent": 0, "watch": 1}
    return sorted(out, key=lambda x: order[x["severity"]])


def _fmt(k: Dict) -> str:
    parts = [f"spend ${k['spend']:,.2f}", f"conv {k['conversions']:g}"]
    if k.get("cpa") is not None:
        parts.append(f"CPA ${k['cpa']:,.2f}")
    if k.get("ctr_pct") is not None:
        parts.append(f"CTR {k['ctr_pct']}%")
    if k.get("roas") is not None:
        parts.append(f"ROAS {k['roas']}")
    return " · ".join(parts)


def to_text(s: Dict) -> str:
    """Compact text for agents (~15-25 lines per client)."""
    t = s["targets"]
    lines = [f"## {s['name']} ({s['client']}) · data day {s['date']}"]
    tg = [f"plan ${t['monthly_plan_usd']:,.0f}" if t["monthly_plan_usd"] else None,
          f"cap ${t['monthly_cap_usd']:,.0f}" if t["monthly_cap_usd"] else None,
          f"target CPA ${t['target_cpa_usd']:,.2f}" if t["target_cpa_usd"] else None,
          f"target ROAS {t['target_roas']}" if t["target_roas"] else None]
    lines.append("Targets: " + (", ".join(x for x in tg if x) or "none set"))
    lines.append(f"Yesterday: {_fmt(s['yesterday'])}")
    lines.append(f"7-day avg/day: {_fmt(s['avg_7d'])}")
    lines.append(f"Month to date: {_fmt(s['mtd'])}")
    if s.get("pace"):
        p = s["pace"]
        lines.append(f"Pacing: projected ${p['projected_month']:,.0f} vs plan ${p['plan']:,.0f} ({p['projected_vs_plan_pct']:+}%)")
    if s.get("cap_used_pct") is not None:
        lines.append(f"Cap used: {s['cap_used_pct']}%")
    for p, d in s["platforms"].items():
        lines.append(f"- {NAMES[p]}: yesterday {_fmt(d['yesterday'])} | 7d avg {_fmt(d['avg_7d'])}")
    if s["signals"]:
        lines.append("Signals:")
        lines += [f"  [{x['severity'].upper()}] {x['code']} ({x['platform']}): {x['detail']}" for x in s["signals"]]
    else:
        lines.append("Signals: none")
    return "\n".join(lines)


# ------------------------------------------------------------------ report numbers (weekly / monthly)
def _pct(cur, prev) -> Optional[float]:
    if cur is None or not prev:
        return None
    return round((cur / prev - 1) * 100, 1)


def period_summary(rows: List[Dict], start: date, end: date) -> Dict:
    """Totals for [start, end] vs the previous period of the same length, overall and per platform.
    Reports copy these numbers as they are; the writer adds only the commentary."""
    length = (end - start).days + 1
    p_end = start - timedelta(days=1)
    p_start = p_end - timedelta(days=length - 1)
    rows = [r for r in rows if r.get("platform") in PLATFORMS]
    sel = lambda a, b, p=None: [r for r in rows if a.isoformat() <= str(r["date"]) <= b.isoformat()  # noqa: E731
                               and (p is None or r["platform"] == p)]
    def block(p=None):
        cur, prev = kpis(sel(start, end, p)), kpis(sel(p_start, p_end, p))
        return {"current": cur, "previous": prev,
                "change_pct": {k: _pct(cur[k], prev[k]) for k in ("spend", "clicks", "conversions", "value", "cpa", "ctr_pct", "roas")}}
    out = {"period": [start.isoformat(), end.isoformat()], "previous_period": [p_start.isoformat(), p_end.isoformat()],
           "total": block(), "platforms": {}}
    for p in PLATFORMS:
        if sel(start, end, p) or sel(p_start, p_end, p):
            out["platforms"][p] = block(p)
    return out


def period_markdown(ps: Dict) -> str:
    """Markdown table ready to paste into a report (numbers only)."""
    def money(v):
        return "—" if v is None else f"${v:,.2f}"
    def ch(v):
        return "—" if v is None else f"{v:+.1f}%"
    lines = [f"Period {ps['period'][0]} to {ps['period'][1]} · compared with {ps['previous_period'][0]} to {ps['previous_period'][1]}", "",
             "| Platform | Spend | Δ | Conversions | Δ | Cost per conversion | Δ | Clicks | CTR | ROAS |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    rows = [("Total", ps["total"])] + [(NAMES[p], b) for p, b in ps["platforms"].items()]
    for name, b in rows:
        c, d = b["current"], b["change_pct"]
        lines.append(f"| {name} | {money(c['spend'])} | {ch(d['spend'])} | {c['conversions']:g} | {ch(d['conversions'])} | "
                     f"{money(c['cpa'])} | {ch(d['cpa'])} | {c['clicks']:,.0f} | "
                     f"{'—' if c['ctr_pct'] is None else str(c['ctr_pct']) + '%'} | {'—' if c['roas'] is None else c['roas']} |")
    lines.append("")
    lines.append("Source: Supabase daily_metrics (synced daily from Google Ads, Meta and TikTok). Δ = change vs previous period.")
    return "\n".join(lines)


# ------------------------------------------------------------------ Supabase I/O (stdlib)
class _DB:
    def __init__(self):
        self.url = os.environ["SUPABASE_URL"].rstrip("/") + "/rest/v1"
        key = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
        self.h = {"apikey": key, "Authorization": f"Bearer {key}", "Content-Type": "application/json"}

    def _req(self, method, path, body=None, prefer=None):
        h = dict(self.h)
        if prefer:
            h["Prefer"] = prefer
        data = json.dumps(body, default=str).encode() if body is not None else None
        with urllib.request.urlopen(urllib.request.Request(self.url + path, data=data, method=method, headers=h), timeout=30) as r:
            raw = r.read().decode()
            return json.loads(raw) if raw else None

    def select(self, table, params):
        return self._req("GET", f"/{table}?{urllib.parse.urlencode(params, safe='(),.*:')}") or []

    def upsert(self, table, rows):
        self._req("POST", f"/{table}", rows, prefer="resolution=merge-duplicates,return=minimal")


CLIENT_FIELDS = "id,slug,name,monthly_plan_usd,monthly_cap_usd,target_cpa_usd,target_roas"


def default_day() -> date:
    now = datetime.now(ZoneInfo("America/Chicago")) if ZoneInfo else datetime.now()
    return now.date() - timedelta(days=1)


def _clients(db: _DB, slug: Optional[str]) -> List[Dict]:
    params = {"select": CLIENT_FIELDS, "active": "eq.true", "slug": "neq.astoundz", "order": "name.asc"}
    if slug:
        params["slug"] = f"eq.{slug}"
    return db.select("clients", params)


def build_all(day: date, slug: Optional[str] = None, db: Optional[_DB] = None) -> List[Dict]:
    db = db or _DB()
    first = min(day.replace(day=1), day - timedelta(days=8))
    snaps = []
    for c in _clients(db, slug):
        rows = db.select("daily_metrics", {
            "select": "date,platform,spend_usd,impressions,clicks,conversions,conv_value_usd",
            "client_id": f"eq.{c['id']}", "and": f"(date.gte.{first.isoformat()},date.lte.{day.isoformat()})"})
        open_alerts = len(db.select("alerts", {"select": "id", "client_id": f"eq.{c['id']}", "status": "in.(open,acknowledged)"}))
        status = db.select("intraday_status", {"select": "*", "client_id": f"eq.{c['id']}"})
        s = build_snapshot(c, day, rows, open_alerts, status)
        db.upsert("client_snapshots", [{"client_id": c["id"], "date": day.isoformat(), "payload": s,
                                        "signals_count": len(s["signals"])}])
        snaps.append(s)
    return snaps


def missing(day: date, db: Optional[_DB] = None) -> List[str]:
    """Slugs of active clients without a stored snapshot for `day` (checked at 04:30 by workflow 11)."""
    db = db or _DB()
    have = {r["client_id"] for r in db.select("client_snapshots", {"select": "client_id", "date": f"eq.{day.isoformat()}"})}
    return [c["slug"] for c in _clients(db, None) if c["id"] not in have]


def load(day: date, slug: Optional[str] = None, db: Optional[_DB] = None) -> List[Dict]:
    db = db or _DB()
    out = []
    for c in _clients(db, slug):
        rows = db.select("client_snapshots", {"select": "payload", "client_id": f"eq.{c['id']}", "date": f"eq.{day.isoformat()}"})
        out.append(rows[0]["payload"] if rows else None)
    if any(s is None for s in out):  # not built yet (sync late): build now so nobody falls back to live queries
        return build_all(day, slug, db)
    return out


def demo() -> Dict:
    day = date(2026, 11, 25)
    rows = []
    for i in range(25):
        d = (day - timedelta(days=24 - i)).isoformat()
        rows.append({"date": d, "platform": "google", "spend_usd": 280, "impressions": 9000, "clicks": 400, "conversions": 10, "conv_value_usd": 0})
        rows.append({"date": d, "platform": "meta", "spend_usd": 160, "impressions": 30000, "clicks": 600,
                     "conversions": 0 if d == day.isoformat() else 5, "conv_value_usd": 0})
    c = {"slug": "acme-roofing", "name": "ACME Roofing", "monthly_plan_usd": 15000, "monthly_cap_usd": 16000, "target_cpa_usd": 40}
    return build_snapshot(c, day, rows, open_alerts=1)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("build", "show"):
        sp = sub.add_parser(name)
        sp.add_argument("--date", help="data day YYYY-MM-DD (default: yesterday, America/Chicago)")
        sp.add_argument("--client", help="client slug (default: all active clients)")
        sp.add_argument("--all", action="store_true", help="all active clients (default when --client is absent)")
        sp.add_argument("--json", action="store_true")
    pp = sub.add_parser("period")
    pp.add_argument("--client", required=True)
    pp.add_argument("--from", dest="start", required=True)
    pp.add_argument("--to", dest="end", required=True)
    pp.add_argument("--json", action="store_true")
    ck = sub.add_parser("check")
    ck.add_argument("--date")
    sub.add_parser("demo")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        day = date.fromisoformat(a.date) if a.date else default_day()
        miss = missing(day)
        print(json.dumps({"date": day.isoformat(), "missing": miss}))
        return 1 if miss else 0
    if a.cmd == "period":
        start, end = date.fromisoformat(a.start), date.fromisoformat(a.end)
        db = _DB()
        cl = _clients(db, a.client)
        if not cl:
            print(f"error: unknown or inactive client {a.client!r}", file=sys.stderr)
            return 2
        first = start - timedelta(days=(end - start).days + 1)
        rows = db.select("daily_metrics", {
            "select": "date,platform,spend_usd,impressions,clicks,conversions,conv_value_usd",
            "client_id": f"eq.{cl[0]['id']}", "and": f"(date.gte.{first.isoformat()},date.lte.{end.isoformat()})"})
        ps = period_summary(rows, start, end)
        print(json.dumps(ps, indent=2) if a.json else period_markdown(ps))
        return 0
    if a.cmd == "demo":
        s = demo()
        print(to_text(s))
        return 0
    day = date.fromisoformat(a.date) if a.date else default_day()
    snaps = build_all(day, a.client) if a.cmd == "build" else load(day, a.client)
    if a.json:
        print(json.dumps(snaps, indent=2))
    else:
        print("\n\n".join(to_text(s) for s in snaps))
        print(f"\n{len(snaps)} client(s) · {sum(1 for s in snaps if s['signals'])} with signals")
    return 0


if __name__ == "__main__":
    sys.exit(main())
