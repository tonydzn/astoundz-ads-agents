"""Tests for the token-saving changes approved on 2026-11-26: daily snapshot + signals, same-day query cache,
A20 model/effort routing and reuse of the daily recap."""
import importlib
import os
import sys
import types
from datetime import date, timedelta

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import query_cache  # noqa: E402
import snapshot  # noqa: E402
from concierge import service as svc  # noqa: E402
from tests.test_concierge import FakeDB  # noqa: E402

DAY = date(2026, 11, 25)
CLIENT = {"slug": "acme", "name": "ACME Roofing", "monthly_plan_usd": 15000, "monthly_cap_usd": 16000, "target_cpa_usd": 40}


def rows(meta_conv_yesterday=5, google_spend_yesterday=280, days=25):
    out = []
    for i in range(days):
        d = DAY - timedelta(days=days - 1 - i)
        last = d == DAY
        out.append({"date": d.isoformat(), "platform": "google", "spend_usd": google_spend_yesterday if last else 280,
                    "impressions": 9000, "clicks": 400, "conversions": 10, "conv_value_usd": 0})
        out.append({"date": d.isoformat(), "platform": "meta", "spend_usd": 160, "impressions": 30000, "clicks": 600,
                    "conversions": meta_conv_yesterday if last else 5, "conv_value_usd": 0})
    return out


def codes(s):
    return {(x["code"], x["platform"]) for x in s["signals"]}


# ---------------------------------------------------------------- snapshot

def test_snapshot_math():
    s = snapshot.build_snapshot(CLIENT, DAY, rows())
    assert s["yesterday"]["spend"] == 440 and s["yesterday"]["conversions"] == 15
    assert s["avg_7d"]["spend"] == 440
    assert s["mtd"]["spend"] == 440 * 25
    assert s["pace"]["projected_month"] == pytest.approx(13200)
    assert s["cap_used_pct"] == pytest.approx(68.8)


def test_quiet_day_has_only_pacing_signal():
    s = snapshot.build_snapshot(dict(CLIENT, monthly_plan_usd=13000), DAY, rows())
    assert codes(s) == set()


def test_spend_without_conversions_and_tracking():
    s = snapshot.build_snapshot(CLIENT, DAY, rows(meta_conv_yesterday=0))
    assert ("spend_no_conversions", "meta") in codes(s)
    assert ("tracking_check", "meta") in codes(s)
    assert s["signals"][0]["severity"] == "urgent"


def test_spend_swing_and_cap():
    s = snapshot.build_snapshot(dict(CLIENT, monthly_cap_usd=11500), DAY, rows(google_spend_yesterday=500))
    assert ("spend_swing", "google") in codes(s)
    assert ("cap_near", "all") in codes(s)


def test_cpa_over_target():
    s = snapshot.build_snapshot(dict(CLIENT, target_cpa_usd=20), DAY, rows())
    assert ("cpa_over_target", "google") in codes(s)  # 7-day CPA $28 vs $20 target


def test_snapshot_text_is_compact():
    text = snapshot.to_text(snapshot.build_snapshot(CLIENT, DAY, rows(meta_conv_yesterday=0)))
    assert "Signals:" in text and "[URGENT]" in text
    assert len(text.splitlines()) < 25


def test_ignores_ga4_rows():
    r = rows() + [{"date": DAY.isoformat(), "platform": "ga4", "spend_usd": 0, "clicks": 999, "conversions": 50}]
    assert snapshot.build_snapshot(CLIENT, DAY, r)["yesterday"]["conversions"] == 15


# ---------------------------------------------------------------- query cache

def test_query_cache_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(query_cache, "CACHE_DIR", str(tmp_path))
    q = "SELECT campaign.name, metrics.cost_micros FROM campaign"
    assert query_cache.get("acme", "google", q) is None
    query_cache.put("acme", "google", q, "Brand | $120\nGeneric | $300")
    assert query_cache.get("acme", "google", "  select campaign.name,  metrics.cost_micros FROM campaign ") == "Brand | $120\nGeneric | $300"
    assert query_cache.get("other-client", "google", q) is None  # never shared across clients


def test_query_cache_rejects_pii_and_bad_slug(tmp_path, monkeypatch):
    monkeypatch.setattr(query_cache, "CACHE_DIR", str(tmp_path))
    with pytest.raises(ValueError):
        query_cache.put("acme", "meta", "leads", "John, john@x.com")
    with pytest.raises(ValueError):
        query_cache.put("../etc", "meta", "q", "ok")


# ---------------------------------------------------------------- A20 model routing and recap reuse

def _llm():
    try:
        import anthropic  # noqa: F401
    except ImportError:  # the SDK is installed only for the concierge image; stub it for this unit test
        stub = types.ModuleType("anthropic")
        stub.Anthropic = object
        stub.RateLimitError = stub.APIStatusError = stub.APIConnectionError = Exception
        sys.modules["anthropic"] = stub
    return importlib.import_module("concierge.llm")


def test_model_and_effort_per_task():
    llm = _llm()
    assert llm.settings_for("report") == (llm.MODEL, llm.EFFORT_REPORT)
    assert llm.settings_for("chat") == (llm.MODEL, llm.EFFORT_CHAT)
    assert llm.settings_for("retry")[0] == llm.ESCALATION_MODEL


def test_tasks_passed_to_generator(monkeypatch):
    monkeypatch.setattr(svc, "raise_alert", lambda *a, **k: True)
    seen = []
    drafts = iter(["Urgent: you spent $9,999!", "All good! 🙂"])

    def gen(facts_text, history, instruction, task="chat"):
        seen.append(task)
        return next(drafts)

    svc.Concierge(FakeDB("live"), gen).handle_inbound("+17135550100", "how are we doing?")
    assert seen == ["chat", "retry"]  # the guardrail rewrite goes to the stronger model


class RecapDB(FakeDB):
    def todays_report(self, client_id, day, tz):
        return "Good morning! Yesterday: 18 conversions. 🙂"


def test_report_command_reuses_todays_recap(monkeypatch):
    calls = []
    out = svc.Concierge(RecapDB("live"), lambda *a: calls.append(a) or "new text").handle_inbound("+17135550100", "REPORT")
    assert calls == []  # no model call
    assert out["deliver"][0]["text"] == "Good morning! Yesterday: 18 conversions. 🙂"


def test_report_without_saved_recap_generates(monkeypatch):
    monkeypatch.setattr(svc, "raise_alert", lambda *a, **k: True)
    tasks = []
    svc.Concierge(FakeDB("live"), lambda f, h, i, t="chat": tasks.append(t) or "All good! 🙂").handle_inbound("+17135550100", "REPORT")
    assert tasks == ["report"]


# ---------------------------------------------------------------- report numbers (proposal 6)

def test_period_summary_vs_previous():
    r = rows(days=14)
    ps = snapshot.period_summary(r, DAY - timedelta(days=6), DAY)
    assert ps["previous_period"] == [(DAY - timedelta(days=13)).isoformat(), (DAY - timedelta(days=7)).isoformat()]
    assert ps["total"]["current"]["spend"] == 440 * 7
    assert ps["total"]["change_pct"]["spend"] == 0.0
    assert set(ps["platforms"]) == {"google", "meta"}


def test_period_markdown_table():
    md = snapshot.period_markdown(snapshot.period_summary(rows(days=14), DAY - timedelta(days=6), DAY))
    assert "| Total | $3,080.00 |" in md and "| Google Ads |" in md and "Source:" in md


# ---------------------------------------------------------------- review fixes (2026-11-26)

def test_cache_allows_ids_and_micros(tmp_path, monkeypatch):
    monkeypatch.setattr(query_cache, "CACHE_DIR", str(tmp_path))
    query_cache.put("acme", "google", "q", "customer 482-119-3307 | campaign 21456789012 | cost_micros 120000000")
    for bad in ("call +1 713 555 0142", "(713) 555-0142", "mark@acme.com"):
        with pytest.raises(ValueError):
            query_cache.put("acme", "google", "q2", bad)


def test_new_client_has_no_false_swings():
    r = [{"date": (DAY - timedelta(days=i)).isoformat(), "platform": "google", "spend_usd": 100, "impressions": 1000,
          "clicks": 50, "conversions": 5} for i in range(4)]
    s = snapshot.build_snapshot({"slug": "new", "name": "New"}, DAY, r)
    assert s["platforms"]["google"]["avg_7d"]["spend"] == 100
    assert codes(s) == set()


def test_missing_sync_flags_data_gap_not_swings():
    r = [x for x in rows() if not (x["platform"] == "meta" and x["date"] == DAY.isoformat())]
    s = snapshot.build_snapshot(CLIENT, DAY, r)
    assert ("data_missing", "meta") in codes(s)
    assert not any(c[1] == "meta" and c[0] != "data_missing" for c in codes(s))


def test_assistant_and_snapshot_use_the_same_numbers():
    from concierge import core
    r = rows()
    facts = core.build_daily_facts({"name": "ACME"}, DAY, r, 15000, [], {})
    snap = snapshot.build_snapshot(CLIENT, DAY, r)
    assert facts["yesterday_total"]["spend"] == snap["yesterday"]["spend"]
    assert facts["yesterday_total"]["cost_per_conversion"] == snap["yesterday"]["cpa"]
    assert facts["month_to_date"]["spend"] == snap["mtd"]["spend"]
    assert facts["month_to_date"]["pacing"]["expected_by_now"] == snap["pace"]["expected_by_now"]


# ---------------------------------------------------------------- ad notes and usage log (review items 6 and 8)
import ad_notes  # noqa: E402
import usage_log  # noqa: E402


def test_ad_note_rules():
    assert ad_notes.problems("Getting more budget: it is the cheapest source of leads.") == []
    assert ad_notes.problems("We guarantee 50 leads") != []
    assert ad_notes.problems("Call Mark at +1 713 555 0142") != []
    assert ad_notes.problems("x" * 300) != []


def test_usage_record_from_claude_json():
    rec = usage_log.record_from({"total_cost_usd": 0.4123, "usage": {"input_tokens": 12000, "output_tokens": 900,
                                 "cache_read_input_tokens": 8000}, "result": "secret text"}, "daily-check")
    assert rec["input_tokens"] == 12000 and rec["cost_usd"] == 0.4123 and rec["cache_creation_input_tokens"] is None
    assert "result" not in rec


# ---------------------------------------------------------------- intraday guard + status in the snapshot
from datetime import datetime, timezone  # noqa: E402
import intraday_guard  # noqa: E402

NOW = datetime(2026, 11, 26, 20, 0, tzinfo=timezone.utc)


def st(platform="google", **kw):
    base = {"platform": platform, "checked_at": NOW.isoformat(), "spend_today": 100, "daily_budget": 300,
            "account_status": "active", "billing_ok": True, "disapproved_ads": 0, "active_ads": 5,
            "campaigns_no_delivery_6h": 0, "tracking_ok": True}
    base.update(kw)
    return base


def gcodes(res):
    return [(a["code"], a["platform"]) for a in res["alerts"]]


def test_guard_quiet_account():
    res = intraday_guard.evaluate({"slug": "acme", "monthly_cap_usd": 15000}, [st()], 9000, {"google": 280}, NOW, 0.5)
    assert res == {"alerts": [], "actions": []}


def test_guard_pauses_at_cap():
    res = intraday_guard.evaluate({"slug": "acme", "monthly_cap_usd": 15000}, [st(spend_today=200), st("meta", spend_today=50)],
                                  14800, {}, NOW, 0.5)
    assert ("AL-02", "multi") in gcodes(res)
    assert {a["platform"] for a in res["actions"]} == {"google", "meta"}
    assert all(a["action"] == "pause_all" for a in res["actions"])


def test_guard_forecast_warns_without_pausing():
    res = intraday_guard.evaluate({"slug": "acme", "monthly_cap_usd": 15000}, [st(spend_today=400)], 14400, {}, NOW, 0.5)
    al02 = [a for a in res["alerts"] if a["code"] == "AL-02"]
    assert al02 and al02[0]["campaign"] == "pace-forecast" and res["actions"] == []


def test_guard_status_spend_and_stale():
    old = NOW.replace(hour=15).isoformat()
    res = intraday_guard.evaluate({"slug": "acme", "monthly_cap_usd": 0}, [
        st(spend_today=700),                                               # 233% of the daily budget
        st("meta", billing_ok=False, billing_note="card declined", disapproved_ads=2, active_ads=0, tracking_ok=False,
           account_status="under_review", campaigns_no_delivery_6h=1),
        st("tiktok", checked_at=old)], 0, {"google": 280}, NOW, 0.5)
    c = gcodes(res)
    for code in [("AL-03", "google"), ("AL-10", "meta"), ("AL-11", "meta"), ("AL-07", "meta"), ("AL-09", "meta"),
                 ("AL-12", "meta"), ("AL-23", "tiktok")]:
        assert code in c, code
    assert [a for a in res["alerts"] if a["code"] == "AL-11"][0]["severity"] == "P1"  # no active ad left


def test_guard_alerts_are_valid_for_the_router():
    import send_alert
    cat = send_alert.load_catalog()
    res = intraday_guard.demo()
    for a in res["alerts"]:
        send_alert.build_alert(cat, a["code"], a["client"], **{k: v for k, v in a.items() if k not in ("code", "client")})


def test_snapshot_shows_account_problems():
    s = snapshot.build_snapshot(CLIENT, DAY, rows(), status=[{"platform": "meta", "account_status": "suspended",
                                                               "billing_ok": False, "disapproved_ads": 3, "tracking_ok": True}])
    assert {("account_status", "meta"), ("billing", "meta"), ("disapproved_ads", "meta")} <= codes(s)
