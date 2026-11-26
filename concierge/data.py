"""Supabase (PostgREST) access for the concierge. Service-role key, server-side only."""
import json
import os
import urllib.parse
import urllib.request
from datetime import date, datetime, time, timedelta
from typing import Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo


def local_day_bounds(day: date, tz: str) -> Tuple[str, str]:
    """[start, end) of a calendar day in the client's time zone, as ISO strings with UTC offset."""
    z = ZoneInfo(tz or "America/Chicago")
    start = datetime.combine(day, time(0, 0), tzinfo=z)
    end = datetime.combine(day + timedelta(days=1), time(0, 0), tzinfo=z)
    return start.isoformat(), end.isoformat()


class Supabase:
    def __init__(self, url: Optional[str] = None, key: Optional[str] = None):
        self.url = (url or os.environ["SUPABASE_URL"]).rstrip("/") + "/rest/v1"
        key = key or os.environ["SUPABASE_SERVICE_ROLE_KEY"]
        self.headers = {"apikey": key, "Authorization": f"Bearer {key}", "Content-Type": "application/json"}

    def _req(self, method: str, path: str, body=None, prefer: Optional[str] = None):
        headers = dict(self.headers)
        if prefer:
            headers["Prefer"] = prefer
        data = json.dumps(body, default=str).encode() if body is not None else None
        req = urllib.request.Request(self.url + path, data=data, method=method, headers=headers)
        with urllib.request.urlopen(req, timeout=20) as r:
            raw = r.read().decode()
            return json.loads(raw) if raw else None

    def select(self, table: str, params: Dict[str, str]) -> List[Dict]:
        return self._req("GET", f"/{table}?{urllib.parse.urlencode(params, safe='(),.*:')}") or []

    def insert(self, table: str, row: Dict) -> None:
        self._req("POST", f"/{table}", row, prefer="return=minimal")

    def update(self, table: str, match: Dict, values: Dict) -> None:
        q = urllib.parse.urlencode({k: f"eq.{v}" for k, v in match.items()})
        self._req("PATCH", f"/{table}?{q}", values, prefer="return=minimal")

    # ---- domain helpers
    def contacts(self) -> List[Dict]:
        return self.select("client_contacts", {
            "select": "id,client_id,name,phone,active,receives_daily_report", "active": "eq.true"})

    def clients(self, ids: List[str]) -> List[Dict]:
        return self.select("clients", {
            "select": "id,slug,name,monthly_plan_usd,target_cpa_usd,target_roas,concierge_mode,timezone",
            "id": f"in.({','.join(ids)})"})

    def active_concierge_clients(self) -> List[Dict]:
        return self.select("clients", {
            "select": "id,slug,name,monthly_plan_usd,target_cpa_usd,target_roas,concierge_mode,timezone",
            "concierge_mode": "in.(shadow,live)", "active": "eq.true"})

    def client_names_except(self, ids: List[str]) -> List[str]:
        return [r["name"] for r in self.select("clients", {"select": "name", "id": f"not.in.({','.join(ids)})"})]

    def manager_jid(self, client_id: str) -> Optional[str]:
        rows = self.select("alert_recipients", {"select": "whatsapp_jid", "client_id": f"eq.{client_id}", "active": "eq.true"})
        return rows[0]["whatsapp_jid"] if rows else None

    def metrics_for_report(self, client_id: str, day: date) -> List[Dict]:
        first = min(day.replace(day=1), day - timedelta(days=1))  # whole month + the previous day
        return self.select("daily_metrics", {
            "select": "date,platform,spend_usd,impressions,clicks,conversions,conv_value_usd",
            "client_id": f"eq.{client_id}",
            "and": f"(date.gte.{first.isoformat()},date.lte.{day.isoformat()})"})

    def client_actions_on(self, client_id: str, day: date, tz: str = "America/Chicago") -> List[Dict]:
        """Action-log entries with a client-friendly summary, for the client's LOCAL calendar day."""
        start, end = local_day_bounds(day, tz)
        rows = self.select("action_log", {
            "select": "client_summary,at", "client_id": f"eq.{client_id}", "client_summary": "not.is.null",
            "and": f"(at.gte.{start},at.lt.{end})", "order": "at.asc"})
        return [{"action": r["client_summary"]} for r in rows]

    def history(self, contact_ids: List[int], limit: int = 10) -> List[Dict]:
        rows = self.select("concierge_messages", {
            "select": "direction,text,at", "contact_id": f"in.({','.join(map(str, contact_ids))})",
            "kind": "eq.chat", "order": "at.desc", "limit": str(limit)})
        rows.reverse()
        turns = [{"role": "user" if r["direction"] == "in" else "assistant", "content": r["text"]} for r in rows]
        while turns and turns[0]["role"] != "user":  # conversation must start with a user turn
            turns.pop(0)
        merged: List[Dict] = []  # merge consecutive same-role turns
        for t in turns:
            if merged and merged[-1]["role"] == t["role"]:
                merged[-1]["content"] += "\n" + t["content"]
            else:
                merged.append(dict(t))
        if merged and merged[-1]["role"] == "user":  # the new message is appended by the caller
            merged.pop()
        return merged

    def todays_report(self, client_id: str, day: date, tz: str = "America/Chicago") -> Optional[str]:
        """Text of the daily recap already sent to this client today (live mode), to reuse instead of regenerating."""
        start, end = local_day_bounds(day, tz)
        rows = self.select("concierge_messages", {
            "select": "text", "client_id": f"eq.{client_id}", "direction": "eq.out", "kind": "eq.daily_report",
            "and": f"(at.gte.{start},at.lt.{end})", "order": "at.desc", "limit": "1"})
        return rows[0]["text"] if rows else None

    def log_message(self, client_id: Optional[str], contact_id: Optional[int], direction: str, text: str,
                    kind: str = "chat", flagged: Optional[str] = None) -> None:
        rows = self._req("POST", "/concierge_messages", {"client_id": client_id, "contact_id": contact_id,
                                                          "direction": direction, "text": text, "kind": kind},
                         prefer="return=representation")
        if flagged and rows:
            self.insert("concierge_flags", {"message_id": rows[0]["id"], "flag": flagged[:1000]})

    def set_daily_report(self, contact_ids: List[int], enabled: bool) -> None:
        for cid in contact_ids:
            self.update("client_contacts", {"id": cid}, {"receives_daily_report": enabled})
