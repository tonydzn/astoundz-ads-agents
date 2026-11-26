"""Minimal HTTP service for n8n (stdlib server + Anthropic SDK).

POST /inbound        {"from": "<jid or phone>", "text": "..."}   -> {"deliver": [{"instance","to","text"}], ...}
POST /daily-reports  {}                                           -> {"deliver": [...]}
POST /snapshots      {"date": "YYYY-MM-DD"?}                      -> {"built": n, "with_signals": n}  (after the daily sync)
GET  /health

Every request must carry the header X-Concierge-Secret = $CONCIERGE_SECRET. n8n sends each `deliver` item through
Evolution API: instance "clients" (client-facing number) or "alerts" (drafts to the account manager in shadow mode).
"""
import hmac
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .data import Supabase
from .llm import generate
from .service import Concierge

SECRET = os.environ.get("CONCIERGE_SECRET", "")
concierge = None  # created in main(), so importing this module needs no credentials


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: dict) -> None:
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):  # noqa: N802
        if self.path == "/health":
            return self._send(200, {"ok": True})
        self._send(404, {"error": "not found"})

    def do_POST(self):  # noqa: N802
        if not SECRET or not hmac.compare_digest(self.headers.get("X-Concierge-Secret", ""), SECRET):
            return self._send(401, {"error": "unauthorized"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length) or b"{}")
            if self.path == "/inbound":
                text = (payload.get("text") or "").strip()[:2000]
                if not text or not payload.get("from"):
                    return self._send(400, {"error": "from and text are required"})
                return self._send(200, concierge.handle_inbound(payload["from"], text))
            if self.path == "/daily-reports":
                return self._send(200, concierge.daily_reports())
            if self.path == "/snapshots":
                import snapshot  # tools/snapshot.py (on sys.path via service.py)
                from datetime import date as _date
                day = _date.fromisoformat(payload["date"]) if payload.get("date") else snapshot.default_day()
                snaps = snapshot.build_all(day)
                return self._send(200, {"built": len(snaps), "with_signals": sum(1 for x in snaps if x["signals"])})
            return self._send(404, {"error": "not found"})
        except Exception as e:  # noqa: BLE001
            print(f"error: {e!r}", file=sys.stderr)
            return self._send(500, {"error": "internal error"})

    def log_message(self, fmt, *args):  # keep message text out of access logs
        sys.stderr.write("%s %s\n" % (self.command, self.path))


def main() -> None:
    global concierge
    if not SECRET:
        sys.exit("CONCIERGE_SECRET is required")
    concierge = Concierge(Supabase(), generate)
    port = int(os.environ.get("PORT", "8090"))
    print(f"concierge listening on :{port}", file=sys.stderr)
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
