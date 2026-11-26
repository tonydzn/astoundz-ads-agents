"""Concierge orchestration: decides what to reply and where to deliver it. The HTTP layer (server.py) and
n8n only move messages; all rules live here."""
import json
import os
import sys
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


def yesterday_for(tz: Optional[str]) -> date:
    now = datetime.now(ZoneInfo(tz or DEFAULT_TZ)) if ZoneInfo else datetime.now()
    return now.date() - timedelta(days=1)


def raise_alert(code: str, client_slug: str, **kw) -> None:
    """Best effort: alerts must never break the client conversation."""
    url, secret = os.environ.get("ALERTS_WEBHOOK_URL"), os.environ.get("ALERTS_WEBHOOK_SECRET")
    try:
        alert = send_alert.build_alert(send_alert.load_catalog(), code, client_slug, source_agent="client-concierge", **kw)
        if url and secret:
            send_alert.send(alert, url, secret)
    except Exception as e:  # noqa: BLE001
        print(f"alert failed: {e}", file=sys.stderr)


class Concierge:
    def __init__(self, db, llm_generate):
        self.db = db
        self.generate = llm_generate  # (facts_text, history, instruction) -> Optional[str]

    # ---------------------------------------------------------------- facts
    def facts_for(self, clients: List[Dict]) -> Dict:
        per_client = []
        for c in clients:
            day = yesterday_for(c.get("timezone"))
            rows = self.db.metrics_for_report(c["id"], day)
            actions = self.db.client_actions_on(c["id"], day)
            targets = {"cost_per_conversion_target": c.get("target_cpa_usd"), "roas_target": c.get("target_roas")}
            per_client.append(core.build_daily_facts(c, day, rows, c.get("monthly_plan_usd"), actions, targets))
        return per_client[0] if len(per_client) == 1 else {"clients": per_client}

    # ---------------------------------------------------------------- generation with guardrails
    def _safe_text(self, facts: Dict, history: List[Dict], instruction: str, others: List[str]) -> Dict:
        facts_text = core.facts_to_text(facts)
        draft = self.generate(facts_text, history, instruction)
        if draft is None:
            return {"text": None, "handoff": "assistant could not generate an answer", "problems": ["no model output"]}
        text, handoff = core.split_handoff(draft)
        problems = core.check_reply(text, facts, others)
        if problems:
            retry_instr = (instruction + "\n\n(Your previous draft broke these rules: " + "; ".join(problems) +
                           ". Rewrite it following every rule, using only numbers from the FACTS.)")
            draft = self.generate(facts_text, history, retry_instr)
            if draft is not None:
                text, handoff2 = core.split_handoff(draft)
                handoff = handoff or handoff2
                problems = core.check_reply(text, facts, others)
        if problems:
            return {"text": None, "handoff": handoff or "assistant reply failed safety checks", "problems": problems}
        return {"text": text, "handoff": handoff, "problems": []}

    def _deliver(self, client: Dict, to_jid: str, text: str) -> List[Dict]:
        mode = client.get("concierge_mode", "off")
        if mode == "live":
            return [{"instance": "clients", "to": to_jid, "text": text}]
        if mode == "shadow":
            mgr = self.db.manager_jid(client["id"])
            if mgr:
                return [{"instance": "alerts", "to": mgr,
                         "text": f"[DRAFT for {client['name']} - not sent to the client]\n\n{text}"}]
        return []

    # ---------------------------------------------------------------- inbound message
    def handle_inbound(self, from_jid: str, text: str) -> Dict:
        status, contacts = core.identify(from_jid, self.db.contacts())
        if status == "unknown":
            raise_alert("AL-27", "astoundz", platform="multi", evidence="An unregistered number messaged the client assistant")
            self.db.log_message(None, None, "in", text, flagged="unknown_number")
            return {"deliver": [{"instance": "clients", "to": from_jid, "text": core.UNKNOWN_NUMBER_REPLY}]}

        clients = self.db.clients([c["client_id"] for c in contacts])
        primary, contact_ids = clients[0], [c["id"] for c in contacts]
        for c in contacts:
            self.db.log_message(c["client_id"], c["id"], "in", text)

        if all(c.get("concierge_mode", "off") == "off" for c in clients):
            for c in clients:
                raise_alert("AL-26", c["slug"], evidence="Client messaged while the assistant is off for this client")
            return {"deliver": []}

        cmd = core.parse_command(text)
        if cmd in ("STOP", "START"):
            self.db.set_daily_report(contact_ids, cmd == "START")
            reply = core.OPTED_OUT_REPLY if cmd == "STOP" else core.OPTED_IN_REPLY
            self.db.log_message(primary["id"], contact_ids[0], "out", reply, kind="command")
            return {"deliver": self._deliver(primary, from_jid, reply)}

        facts = self.facts_for(clients)
        others = self.db.client_names_except([c["id"] for c in clients])
        history = self.db.history(contact_ids)
        instruction = DAILY_REPORT_INSTRUCTION if cmd == "REPORT" else text
        result = self._safe_text(facts, history, instruction, others)

        if result["text"] is None:
            reply = core.fallback_report(facts) if (cmd == "REPORT" and "clients" not in facts) else core.ERROR_REPLY
        else:
            reply = result["text"]
        if result["handoff"]:
            for c in clients:
                raise_alert("AL-26", c["slug"], evidence=f"Client assistant handoff: {result['handoff'][:200]}",
                            suggested_action="Reply to the client on WhatsApp or call them")
        self.db.log_message(primary["id"], contact_ids[0], "out", reply,
                            flagged="; ".join(result["problems"]) or None)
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
            result = self._safe_text(facts, [], DAILY_REPORT_INSTRUCTION, others)
            text = result["text"] or core.fallback_report(facts)
            for r in recipients:
                jid = core.normalize_phone(r["phone"]) + "@s.whatsapp.net"
                out += self._deliver(client, jid, text)
                self.db.log_message(client["id"], r["id"], "out", text, kind="daily_report",
                                    flagged="; ".join(result["problems"]) or None)
        return {"deliver": out}


def demo_facts_json() -> str:
    """Used by `python3 -m concierge.service --demo` to print example facts (no network)."""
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
