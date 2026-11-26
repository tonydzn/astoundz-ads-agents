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

    def client_actions_on(self, cid, day, tz='America/Chicago'):
        return ACTIONS

    def history(self, ids, limit=10):
        return []

    def log_message(self, client_id, contact_id, direction, text, kind='chat', flagged=None):
        self.logged.append({'client': client_id, 'dir': direction, 'kind': kind, 'flagged': flagged, 'text': text})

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


# ---------------------------------------------------------------- regression tests for the code review fixes

def test_money_and_percent_in_other_formats_are_checked():
    f = facts()
    for bad in ("You invested $ 2,000 yesterday.", "You invested 2,000 dollars yesterday.",
                "That is 2,000 USD.", "CTR improved 12 percent."):
        assert core.check_reply(bad, f), bad


def test_dates_are_not_quotable_figures():
    # report_date is 2026-11-25: "25%" must not be accepted because of the date
    assert core.check_reply("Clicks grew 25% yesterday.", facts())


def test_change_direction_must_match_sign():
    f = facts()  # conversions +5.9% vs previous day
    assert core.check_reply("Conversions were up 5.9% vs the day before.", f) == []
    assert core.check_reply("Conversions were down 5.9% vs the day before.", f)


def test_other_client_name_matches_whole_words_only():
    f = facts()
    assert core.check_reply("Great progress in every place we advertise.", f, other_client_names=["Ace", "Pro"]) == []
    assert core.check_reply("Unlike Ace, you're doing great.", f, other_client_names=["Ace"])


def test_bad_phone_numbers_do_not_break_identification():
    contacts = [{"id": 1, "client_id": "a", "phone": "TBD"}, {"id": 2, "client_id": "b", "phone": "+17135550100"}]
    assert core.identify("+17135550100", contacts)[0] == "single"
    assert core.identify("120363000000000@g.us-broadcast", contacts) == ("unknown", [])
    assert core.identify("status@broadcast", contacts) == ("unknown", [])


def test_mask_pii():
    assert core.mask_pii("send invoice to bob@acme.com or 713-555-0100") == "send invoice to [email] or [phone]"


def test_shadow_drafts_are_logged_as_drafts(monkeypatch):
    monkeypatch.setattr(svc, "raise_alert", lambda *a, **k: True)
    db = FakeDB("shadow")
    svc.Concierge(db, lambda *a: "All good! 🙂").handle_inbound("+17135550100", "hi")
    outs = [m for m in db.logged if m["dir"] == "out"]
    assert outs and all(m["kind"] == "draft" for m in outs)


class MultiDB(FakeDB):
    def contacts(self):
        return [{"id": 10, "client_id": "c1", "phone": "+17135550100"}, {"id": 11, "client_id": "c2", "phone": "+17135550100"}]

    def clients(self, ids):
        return [{"id": "c2", "slug": "zeta", "name": "Zeta Pools", "concierge_mode": "off", "timezone": "America/Chicago"},
                {"id": "c1", "slug": "acme", "name": "ACME Roofing", "monthly_plan_usd": 15000, "concierge_mode": "live", "timezone": "America/Chicago"}]

    def __init__(self):
        super().__init__("live")
        self.fact_clients = []

    def metrics_for_report(self, cid, day):
        self.fact_clients.append(cid)
        return super().metrics_for_report(cid, day)


def test_multi_client_contact_uses_live_client_and_skips_off_ones(monkeypatch):
    monkeypatch.setattr(svc, "raise_alert", lambda *a, **k: True)
    db = MultiDB()
    out = svc.Concierge(db, lambda *a: "Hi! 🙂").handle_inbound("+17135550100", "how are we doing?")
    assert out["deliver"][0]["instance"] == "clients"
    assert db.fact_clients == ["c1"]  # the 'off' client's numbers are never loaded


def test_handoff_alert_with_email_is_masked_and_sent(monkeypatch):
    sent = []
    monkeypatch.setattr(svc.send_alert, "send", lambda alert, url, secret: sent.append(alert))
    monkeypatch.setenv("ALERTS_WEBHOOK_URL", "https://example.invalid/hook")
    monkeypatch.setenv("ALERTS_WEBHOOK_SECRET", "x")
    reply = "I'll ask your account manager. [[HANDOFF: client wants invoice sent to bob@acme.com]]"
    svc.Concierge(FakeDB("live"), lambda *a: reply).handle_inbound("+17135550100", "send invoice to bob@acme.com")
    assert sent and "[email]" in sent[0]["evidence"] and "bob@acme.com" not in sent[0]["evidence"]


def test_unknown_number_alerts_go_to_agency_and_are_rate_limited(monkeypatch):
    calls = []
    monkeypatch.setattr(svc, "raise_alert", lambda code, slug, **k: calls.append((code, slug)) or True)
    svc._last_unknown_alert.clear()
    c = svc.Concierge(FakeDB(), lambda *a: "x")
    c.handle_inbound("+19995550000", "hi")
    c.handle_inbound("+19995550000", "hello?")
    assert calls == [("AL-27", svc.AGENCY_SLUG)]


class BadPhoneDB(FakeDB):
    def contacts(self):
        return [{"id": 10, "client_id": "c1", "phone": "TBD", "receives_daily_report": True},
                {"id": 12, "client_id": "c1", "phone": "+17135550111", "receives_daily_report": True}]


def test_daily_reports_skip_invalid_phone_without_stopping(monkeypatch):
    monkeypatch.setattr(svc, "raise_alert", lambda *a, **k: True)
    out = svc.Concierge(BadPhoneDB("live"), lambda *a: None).daily_reports()
    assert [d["to"] for d in out["deliver"]] == ["17135550111@s.whatsapp.net"]


def test_local_day_bounds_use_client_time_zone():
    from concierge.data import local_day_bounds
    start, end = local_day_bounds(date(2026, 11, 25), "America/Chicago")
    assert start == "2026-11-25T00:00:00-06:00" and end == "2026-11-26T00:00:00-06:00"
