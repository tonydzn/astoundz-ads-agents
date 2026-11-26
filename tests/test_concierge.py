import os
import sys
from datetime import date

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)

from concierge import core  # noqa: E402
from concierge import service as svc  # noqa: E402

ROWS = [
    {"date": "2026-11-25", "platform": "google", "spend_usd": 310, "impressions": 9100, "clicks": 402, "conversions": 11, "conv_value_usd": 0},
    {"date": "2026-11-25", "platform": "meta", "spend_usd": 190, "impressions": 30500, "clicks": 610, "conversions": 7, "conv_value_usd": 0},
    {"date": "2026-11-24", "platform": "google", "spend_usd": 295, "impressions": 8800, "clicks": 380, "conversions": 9, "conv_value_usd": 0},
    {"date": "2026-11-24", "platform": "meta", "spend_usd": 205, "impressions": 31000, "clicks": 590, "conversions": 8, "conv_value_usd": 0},
]
ACTIONS = [{"action": "Blocked 6 irrelevant searches to focus budget on ready-to-buy customers"}]


def facts():
    return core.build_daily_facts({"name": "ACME Roofing"}, date(2026, 11, 25), ROWS, 15000, ACTIONS,
                                  {"cost_per_conversion_target": 80})


# ---------------------------------------------------------------- identification

def test_normalize_phone_variants():
    assert core.normalize_phone("+1 (713) 555-0100") == "17135550100"
    assert core.normalize_phone("7135550100") == "17135550100"
    assert core.normalize_phone("17135550100@s.whatsapp.net") == "17135550100"
    with pytest.raises(ValueError):
        core.normalize_phone("123")


def test_identify():
    contacts = [{"id": 1, "client_id": "a", "phone": "+17135550100"}, {"id": 2, "client_id": "b", "phone": "+17135550100"},
                {"id": 3, "client_id": "c", "phone": "+12815550199", "active": False}]
    assert core.identify("17135550100@s.whatsapp.net", contacts)[0] == "multiple"
    assert core.identify("+12815550199", contacts)[0] == "unknown"
    assert core.identify("+19995550000", contacts) == ("unknown", [])


def test_commands():
    assert core.parse_command(" stop ") == "STOP"
    assert core.parse_command("Report") == "REPORT"
    assert core.parse_command("how much did we spend?") is None


# ---------------------------------------------------------------- facts

def test_daily_facts_math():
    f = facts()
    t = f["yesterday_total"]
    assert t["spend"] == 500 and t["clicks"] == 1012 and t["conversions"] == 18
    assert t["cost_per_conversion"] == pytest.approx(27.78, abs=0.01)
    assert f["change_vs_previous_day_pct"]["conversions"] == pytest.approx(5.9, abs=0.1)
    assert f["month_to_date"]["pacing"]["plan"] == 15000
    assert f["team_reviewed_account"] is True
    assert "Google Ads" in f["by_platform"]


# ---------------------------------------------------------------- guardrails

def test_good_reply_passes():
    reply = ("Good morning ACME Roofing! ☀️ Yesterday you got 18 conversions at $27.78 each, well below your $80 target. "
             "Our team blocked 6 irrelevant searches to keep budget on ready-to-buy customers.")
    assert core.check_reply(reply, facts()) == []


def test_invented_number_blocked():
    problems = core.check_reply("You spent $650 yesterday and conversions rose 40%.", facts())
    assert any("$650" in p for p in problems) and any("40%" in p for p in problems)


def test_alarm_internal_and_promise_blocked():
    assert core.check_reply("This is urgent, conversions crashed.", facts())
    assert core.check_reply("We raised an AL-05 P1 alert.", facts())
    assert core.check_reply("We guarantee more leads next week.", facts())


def test_other_client_and_pii_blocked():
    assert core.check_reply("Unlike Bayou Law, you're doing great.", facts(), other_client_names=["Bayou Law"])
    assert core.check_reply("Contact john@example.com", facts())
    assert core.check_reply("Call 713-555-0100", facts())


def test_handoff_tag_split():
    text, reason = core.split_handoff("Sure, I'll ask your manager.\n[[HANDOFF: client wants to double the budget]]")
    assert text == "Sure, I'll ask your manager." and reason == "client wants to double the budget"


def test_fallback_report_passes_its_own_guardrails():
    f = facts()
    assert core.check_reply(core.fallback_report(f), f) == []


# ---------------------------------------------------------------- service with fakes

class FakeDB:
    def __init__(self, mode="live"):
        self.mode, self.logged, self.report_flags = mode, [], {}

    def contacts(self):
        return [{"id": 10, "client_id": "c1", "phone": "+17135550100", "receives_daily_report": True}]

    def clients(self, ids):
        return [{"id": "c1", "slug": "acme", "name": "ACME Roofing", "monthly_plan_usd": 15000,
                 "target_cpa_usd": 80, "concierge_mode": self.mode, "timezone": "America/Chicago"}]

    def active_concierge_clients(self):
        return self.clients(["c1"]) if self.mode != "off" else []

    def client_names_except(self, ids):
        return ["Bayou Law"]

    def manager_jid(self, cid):
        return "17135559999@s.whatsapp.net"

    def metrics_for_report(self, cid, day):
        return [dict(r, date=str(day) if r["date"] == "2026-11-25" else r["date"]) for r in ROWS]

    def client_actions_on(self, cid, day):
        return ACTIONS

    def history(self, ids, limit=10):
        return []

    def log_message(self, *a, **k):
        self.logged.append((a, k))

    def set_daily_report(self, ids, enabled):
        for i in ids:
            self.report_flags[i] = enabled


def test_unknown_number_gets_generic_reply(monkeypatch):
    monkeypatch.setattr(svc, "raise_alert", lambda *a, **k: None)
    out = svc.Concierge(FakeDB(), lambda *a: "x").handle_inbound("+19995550000", "hi")
    assert out["deliver"][0]["text"] == core.UNKNOWN_NUMBER_REPLY


def test_live_mode_replies_to_client(monkeypatch):
    monkeypatch.setattr(svc, "raise_alert", lambda *a, **k: None)
    c = svc.Concierge(FakeDB("live"), lambda *a: "Great question! Our team is optimizing your campaigns every day. 🙂")
    out = c.handle_inbound("17135550100@s.whatsapp.net", "How are things going?")
    assert out["deliver"] == [{"instance": "clients", "to": "17135550100@s.whatsapp.net",
                               "text": "Great question! Our team is optimizing your campaigns every day. 🙂"}]


def test_shadow_mode_sends_draft_to_manager(monkeypatch):
    monkeypatch.setattr(svc, "raise_alert", lambda *a, **k: None)
    out = svc.Concierge(FakeDB("shadow"), lambda *a: "All good! 🙂").handle_inbound("+17135550100", "hi")
    assert out["deliver"][0]["instance"] == "alerts"
    assert out["deliver"][0]["to"] == "17135559999@s.whatsapp.net"
    assert out["deliver"][0]["text"].startswith("[DRAFT for ACME Roofing")


def test_bad_drafts_fall_back_and_hand_off(monkeypatch):
    alerts = []
    monkeypatch.setattr(svc, "raise_alert", lambda code, slug, **k: alerts.append(code))
    out = svc.Concierge(FakeDB("live"), lambda *a: "Urgent: you spent $9,999!").handle_inbound("+17135550100", "spend?")
    assert out["deliver"][0]["text"] == core.ERROR_REPLY
    assert alerts == ["AL-26"]


def test_stop_command(monkeypatch):
    db = FakeDB("live")
    out = svc.Concierge(db, lambda *a: None).handle_inbound("+17135550100", "STOP")
    assert db.report_flags == {10: False} and out["deliver"][0]["text"] == core.OPTED_OUT_REPLY


def test_daily_report_uses_fallback_when_model_unavailable(monkeypatch):
    out = svc.Concierge(FakeDB("live"), lambda *a: None).daily_reports()
    assert len(out["deliver"]) == 1
    assert "recap for ACME Roofing" in out["deliver"][0]["text"]
