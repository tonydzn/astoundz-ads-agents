"""Concierge orchestration: decides what to reply and where to deliver it. The HTTP layer (server.py) and
n8n only move messages; all rules live here."""
import json
import os
import sys
import time
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None  # type: ignore

from . import core
from .prompts import DAILY_REPORT_INSTRUCTION

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import send_alert  # noqa: E402

DEFAULT_TZ = "America/Chicago"
# Internal client row that receives agency-level alerts (seeded in supabase/schema.sql; its account manager = agency admin).
AGENCY_SLUG = os.environ.get("AGENCY_CLIENT_SLUG", "astoundz")
UNKNOWN_ALERT_EVERY_S = 24 * 3600
_last_unknown_alert: Dict[str, float] = {}


def yesterday_for(tz: Optional[str]) -> date:
    now = datetime.now(ZoneInfo(tz or DEFAULT_TZ)) if ZoneInfo else datetime.now()
    return now.date() - timedelta(days=1)


def raise_alert(code: str, client_slug: str, **kw) -> bool:
    """Best effort: alerts must never break the client conversation. Free text is masked for PII first.
    Returns False when the alert could not be built or sent (the caller records it)."""
    for field in ("evidence", "suggested_action", "action_taken"):
        if kw.get(field):
            kw[field] = core.mask_pii(kw[field])
    url, secret = os.environ.get("ALERTS_WEBHOOK_URL"), os.environ.get("ALERTS_WEBHOOK_SECRET")
    try:
        alert = send_alert.build_alert(send_alert.load_catalog(), code, client_slug, source_agent="client-concierge", **kw)
        if url and secret:
            send_alert.send(alert, url, secret)
        return True
    except Exception as e:  # noqa: BLE001
        print(f"alert failed ({code}, {client_slug}): {e}", file=sys.stderr)
        return False


def _mode(c: Dict) -> str:
    return c.get("concierge_mode") or "off"


class Concierge:
    def __init__(self, db, llm_generate):
        self.db = db
        self.generate = llm_generate  # (facts_text, history, instruction, task) -> Optional[str]

    # ---------------------------------------------------------------- facts
    def facts_for(self, clients: List[Dict]) -> Dict:
        per_client = []
        for c in clients:
            tz = c.get("timezone") or DEFAULT_TZ
            day = yesterday_for(tz)
            rows = self.db.metrics_for_report(c["id"], day)
            actions = self.db.client_actions_on(c["id"], day, tz)
            targets = {"cost_per_conversion_target": c.get("target_cpa_usd"), "roas_target": c.get("target_roas")}
            per_client.append(core.build_daily_facts(c, day, rows, c.get("monthly_plan_usd"), actions, targets))
        return per_client[0] if len(per_client) == 1 else {"clients": per_client}

    # ---------------------------------------------------------------- generation with guardrails
    def _safe_text(self, facts: Dict, history: List[Dict], instruction: str, others: List[str], task: str = "chat") -> Dict:
        facts_text = core.facts_to_text(facts)
        draft = self.generate(facts_text, history, instruction, task)
        if draft is None:
            return {"text": None, "handoff": "assistant could not generate an answer", "problems": ["no model output"]}
        text, handoff = core.split_handoff(draft)
        problems = core.check_reply(text, facts, others)
        if problems:
            retry_instr = (instruction + "\n\n(Your previous draft broke these rules: " + "; ".join(problems) +
                           ". Rewrite it following every rule, using only numbers from the FACTS.)")
            draft = self.generate(facts_text, history, retry_instr, "retry")  # stronger model for the rewrite
            if draft is not None:
                text, handoff2 = core.split_handoff(draft)
                handoff = handoff or handoff2
                problems = core.check_reply(text, facts, others)
        if problems:
            return {"text": None, "handoff": handoff or "assistant reply failed safety checks", "problems": problems}
        return {"text": text, "handoff": handoff, "problems": []}

    def _deliver(self, client: Dict, to_jid: str, text: str) -> List[Dict]:
        mode = _mode(client)
        if mode == "live":
            return [{"instance": "clients", "to": to_jid, "text": text}]
        if mode == "shadow":
            mgr = self.db.manager_jid(client["id"])
            if mgr:
                return [{"instance": "alerts", "to": mgr,
                         "text": f"[DRAFT for {client['name']} - not sent to the client]\n\n{text}"}]
        return []

    def _log_out(self, client: Dict, contact_id: Optional[int], text: str, kind: str, flagged: Optional[str]) -> None:
        """Shadow-mode drafts are stored as kind 'draft': never shown in the portal, never replayed as history."""
        if _mode(client) == "shadow":
            kind = "draft"
        elif _mode(client) != "live":
            return
        self.db.log_message(client["id"], contact_id, "out", text, kind=kind, flagged=flagged)

    # ---------------------------------------------------------------- inbound message
    def handle_inbound(self, from_jid: str, text: str) -> Dict:
        status, contacts = core.identify(from_jid, self.db.contacts())
        if status == "unknown":
            self.db.log_message(None, None, "in", text, flagged="unknown_number")
            key = core.safe_phone(from_jid) or from_jid
            now = time.time()
            if now - _last_unknown_alert.get(key, 0) > UNKNOWN_ALERT_EVERY_S:
                _last_unknown_alert[key] = now
                raise_alert("AL-27", AGENCY_SLUG, platform="multi",
                            evidence="An unregistered number messaged the client assistant")
            return {"deliver": [{"instance": "clients", "to": from_jid, "text": core.UNKNOWN_NUMBER_REPLY}]}

        all_clients = self.db.clients([c["client_id"] for c in contacts])
        for c in contacts:
            self.db.log_message(c["client_id"], c["id"], "in", text)

        # Only clients with the assistant on take part. Live clients take precedence; ties broken by name, so the
        # choice never depends on database row order.
        active = sorted([c for c in all_clients if _mode(c) != "off"], key=lambda c: (_mode(c) != "live", c["name"]))
        if not active:
            for c in all_clients:
                raise_alert("AL-26", c["slug"], evidence="Client messaged while the assistant is off for this client")
            return {"deliver": []}
        primary = active[0]
        active_ids = {c["id"] for c in active}
        contact_ids = [c["id"] for c in contacts]
        primary_contact = next((c["id"] for c in contacts if c["client_id"] == primary["id"]), contact_ids[0])

        cmd = core.parse_command(text)
        if cmd in ("STOP", "START"):
            self.db.set_daily_report(contact_ids, cmd == "START")
            reply = core.OPTED_OUT_REPLY if cmd == "STOP" else core.OPTED_IN_REPLY
            self._log_out(primary, primary_contact, reply, "command", None)
            return {"deliver": self._deliver(primary, from_jid, reply)}

        # REPORT on a day the recap already went out: resend the approved recap, no new model call.
        if cmd == "REPORT" and len(active) == 1 and _mode(primary) == "live" and hasattr(self.db, "todays_report"):
            tz = primary.get("timezone") or DEFAULT_TZ
            today = datetime.now(ZoneInfo(tz)).date() if ZoneInfo else date.today()
            saved = self.db.todays_report(primary["id"], today, tz)
            if saved:
                self._log_out(primary, primary_contact, saved, "chat", "reused daily recap")
                return {"deliver": self._deliver(primary, from_jid, saved), "handoff": None}

        facts = self.facts_for(active)
        others = self.db.client_names_except([c["id"] for c in all_clients])
        history = self.db.history([c["id"] for c in contacts if c["client_id"] in active_ids])
        instruction = DAILY_REPORT_INSTRUCTION if cmd == "REPORT" else text
        result = self._safe_text(facts, history, instruction, others, "report" if cmd == "REPORT" else "chat")

        if result["text"] is None:
            reply = core.fallback_report(facts) if (cmd == "REPORT" and "clients" not in facts) else core.ERROR_REPLY
        else:
            reply = result["text"]
        flags = list(result["problems"])
        if result["handoff"]:
            for c in active:
                ok = raise_alert("AL-26", c["slug"], evidence=f"Client assistant handoff: {result['handoff'][:200]}",
                                 suggested_action="Reply to the client on WhatsApp or call them")
                if not ok:
                    flags.append(f"handoff alert failed for {c['slug']}")
        self._log_out(primary, primary_contact, reply, "chat", "; ".join(flags) or None)
        return {"deliver": self._deliver(primary, from_jid, reply), "handoff": result["handoff"]}

    # ---------------------------------------------------------------- scheduled daily reports
    def daily_reports(self) -> Dict:
        out = []
        contacts = self.db.contacts()
        for client in self.db.active_concierge_clients():
            recipients = [c for c in contacts if c["client_id"] == client["id"] and c.get("receives_daily_report", True)]
            if not recipients:
                continue
            facts = self.facts_for([client])
            others = self.db.client_names_except([client["id"]])
            result = self._safe_text(facts, [], DAILY_REPORT_INSTRUCTION, others, "report")
            text = result["text"] or core.fallback_report(facts)
            for r in recipients:
                phone = core.safe_phone(r.get("phone") or "")
                if not phone:  # one bad row must not stop everyone else's recap
                    raise_alert("AL-23", client["slug"], platform="multi",
                                evidence=f"Client contact #{r['id']} has an invalid phone number; daily recap skipped")
                    continue
                out += self._deliver(client, phone + "@s.whatsapp.net", text)
                self._log_out(client, r["id"], text, "daily_report", "; ".join(result["problems"]) or None)
        return {"deliver": out}


def demo_facts_json() -> str:
    """Used by `python3 -m concierge.service` to print example facts (no network)."""
    rows = [
        {"date": "2026-11-25", "platform": "google", "spend_usd": 310, "impressions": 9100, "clicks": 402, "conversions": 11, "conv_value_usd": 0},
        {"date": "2026-11-25", "platform": "meta", "spend_usd": 190, "impressions": 30500, "clicks": 610, "conversions": 7, "conv_value_usd": 0},
        {"date": "2026-11-24", "platform": "google", "spend_usd": 295, "impressions": 8800, "clicks": 380, "conversions": 9, "conv_value_usd": 0},
    ]
    facts = core.build_daily_facts({"name": "ACME Roofing"}, date(2026, 11, 25), rows, 15000,
                                   [{"action": "Blocked 6 irrelevant searches to focus budget on buyers"}],
                                   {"cost_per_conversion_target": 80})
    return json.dumps(facts, indent=2)


if __name__ == "__main__":
    print(demo_facts_json())
