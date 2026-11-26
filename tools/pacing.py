#!/usr/bin/env python3
"""Budget pacing: month-end forecast (M6) and guarded daily budget recommendation.

Given the month-to-date spend and the plan, it:
  1. Projects month-end spend from the recent run rate.
  2. Flags the client when the projection is outside +/- the tolerance (default 10%) of plan.
  3. Recommends tomorrow's daily budget so the month lands on plan, limited to
     +/- max-change (default 20%) of the current daily budget and never above the monthly cap.
  4. Says whether the ideal change needs human approval (when it exceeds max-change).

No third-party dependencies. Examples:
  python3 tools/pacing.py --plan 9000 --spent 4100 --current-daily 300 --date 2026-11-16
  python3 tools/pacing.py --plan 9000 --cap 9500 --spent 4100 --current-daily 300 \
      --recent 280,310,295,330,305,290,300 --json
"""
import argparse
import calendar
import json
import sys
from datetime import date
from typing import Dict, List, Optional


def days_in_month(d: date) -> int:
    return calendar.monthrange(d.year, d.month)[1]


def forecast(
    plan: float,
    spent: float,
    current_daily: float,
    today: date,
    cap: Optional[float] = None,
    recent: Optional[List[float]] = None,
    max_change: float = 0.20,
    tolerance: float = 0.10,
) -> Dict:
    """Return the pacing forecast and recommendation.

    `spent` is spend through the end of yesterday. Today is not counted as elapsed.
    """
    if plan <= 0:
        raise ValueError("plan must be > 0")
    if spent < 0 or current_daily < 0:
        raise ValueError("spent and current_daily must be >= 0")
    cap = plan if cap is None else cap
    if cap < plan:
        raise ValueError("cap must be >= plan")

    total_days = days_in_month(today)
    elapsed = today.day - 1
    remaining = total_days - elapsed  # includes today

    if recent:
        run_rate = sum(recent) / len(recent)
    elif elapsed > 0:
        run_rate = spent / elapsed
    else:
        run_rate = current_daily

    projected = spent + run_rate * remaining
    deviation = projected / plan - 1.0

    remaining_plan = max(plan - spent, 0.0)
    ideal_daily = remaining_plan / remaining if remaining > 0 else 0.0

    lower = current_daily * (1 - max_change)
    upper = current_daily * (1 + max_change)
    if current_daily == 0:
        recommended = ideal_daily
        needs_approval = ideal_daily > 0
    else:
        recommended = min(max(ideal_daily, lower), upper)
        needs_approval = ideal_daily < lower or ideal_daily > upper

    cap_daily = max(cap - spent, 0.0) / remaining if remaining > 0 else 0.0
    capped_by_cap = False
    if recommended > cap_daily:
        recommended = cap_daily
        capped_by_cap = True
    if needs_approval and ideal_daily > cap_daily:
        ideal_daily = cap_daily

    if spent >= cap:
        status = "CAP_REACHED"
    elif abs(deviation) <= tolerance:
        status = "ON_TRACK"
    elif deviation > 0:
        status = "OVERPACING"
    else:
        status = "UNDERPACING"

    return {
        "date": today.isoformat(),
        "days_elapsed": elapsed,
        "days_remaining_including_today": remaining,
        "plan": round(plan, 2),
        "cap": round(cap, 2),
        "spent_to_date": round(spent, 2),
        "run_rate_daily": round(run_rate, 2),
        "projected_month_end": round(projected, 2),
        "deviation_pct": round(deviation * 100, 1),
        "status": status,
        "current_daily_budget": round(current_daily, 2),
        "ideal_daily_budget": round(ideal_daily, 2),
        "recommended_daily_budget": round(recommended, 2),
        "change_pct": round((recommended / current_daily - 1) * 100, 1) if current_daily else None,
        "needs_approval_for_ideal": needs_approval,
        "limited_by_cap": capped_by_cap,
    }


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--plan", type=float, required=True, help="Planned spend for the month")
    p.add_argument("--cap", type=float, help="Hard monthly cap (defaults to --plan)")
    p.add_argument("--spent", type=float, required=True, help="Spend through end of yesterday")
    p.add_argument("--current-daily", type=float, required=True, help="Current total daily budget")
    p.add_argument("--date", help="Today's date, YYYY-MM-DD (default: today)")
    p.add_argument("--recent", help="Comma-separated recent daily spend, used as the run rate (e.g. the last 7 days)")
    p.add_argument("--max-change", type=float, default=0.20, help="Max automatic change per day (default 0.20)")
    p.add_argument("--tolerance", type=float, default=0.10, help="On-track tolerance (default 0.10)")
    p.add_argument("--json", action="store_true", help="Print JSON only")
    a = p.parse_args(argv)

    today = date.fromisoformat(a.date) if a.date else date.today()
    recent = [float(x) for x in a.recent.split(",")] if a.recent else None
    try:
        r = forecast(a.plan, a.spent, a.current_daily, today, a.cap, recent, a.max_change, a.tolerance)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    if a.json:
        print(json.dumps(r, indent=2))
        return 0

    print(f"Status:      {r['status']} ({r['deviation_pct']:+.1f}% vs plan)")
    print(f"Projected:   ${r['projected_month_end']:,.2f} of ${r['plan']:,.2f} plan (cap ${r['cap']:,.2f})")
    print(f"Run rate:    ${r['run_rate_daily']:,.2f}/day, {r['days_remaining_including_today']} days left")
    print(f"Daily budget: current ${r['current_daily_budget']:,.2f} -> recommended ${r['recommended_daily_budget']:,.2f}"
          + (f" ({r['change_pct']:+.1f}%)" if r["change_pct"] is not None else ""))
    if r["needs_approval_for_ideal"]:
        print(f"APPROVAL NEEDED to go to the ideal ${r['ideal_daily_budget']:,.2f}/day (beyond the automatic limit).")
    if r["limited_by_cap"]:
        print("Recommendation limited by the monthly cap.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
