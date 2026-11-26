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
