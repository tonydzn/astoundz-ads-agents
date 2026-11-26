#!/usr/bin/env python3
"""Send a standard alert to the n8n Alert Router (workflow 9), which delivers it to WhatsApp via Evolution API
and records it in Supabase (visible in the client portal unless the alert code is internal-only).

Alert codes, default severities and portal visibility come from config/alerts-catalog.json.

Examples:
  python3 tools/send_alert.py --code AL-05 --client acme --platform meta \
      --metric conversions_24h --value 0 --threshold "avg 7d = 11/day" \
      --evidence "Pixel last event 26h ago; CAPI ok" \
      --suggested-action "Check the pixel on /thank-you" --source-agent tracking-measurement

  python3 tools/send_alert.py --code AL-00 --client acme --dry-run     # print the payload, send nothing

Environment: ALERTS_WEBHOOK_URL (n8n webhook of workflow 9), ALERTS_WEBHOOK_SECRET (shared secret header).
No third-party dependencies.
"""
import argparse
import json
import os
import re
import secrets
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Dict, List, Optional

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(ROOT, "config", "alerts-catalog.json")
PLATFORMS = ("google", "meta", "tiktok", "ga4", "crm", "site", "n8n", "multi")
ID_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O/1/I to avoid typos when replying


def load_catalog(path: str = CATALOG_PATH) -> Dict:
    with open(path) as f:
        return json.load(f)


def new_alert_id(n: int = 5) -> str:
    return "".join(secrets.choice(ID_ALPHABET) for _ in range(n))


def build_alert(catalog: Dict, code: str, client: str, platform: str = "multi", severity: Optional[str] = None,
                title: Optional[str] = None, campaign: Optional[str] = None, metric: Optional[str] = None,
                value: Optional[str] = None, threshold: Optional[str] = None, evidence: Optional[str] = None,
                action_taken: Optional[str] = None, suggested_action: Optional[str] = None,
                link: Optional[str] = None, source_agent: Optional[str] = None,
                detected_at: Optional[str] = None) -> Dict:
    alerts = catalog["alerts"]
    if code not in alerts:
        raise ValueError(f"unknown alert code {code}; see config/alerts-catalog.json")
    spec = alerts[code]
    allowed = spec.get("severity_options", [spec["severity"]])
    sev = severity or spec["severity"]
    if sev not in allowed:
        raise ValueError(f"{code} severity must be one of {allowed}")
    if not re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", client):
        raise ValueError("client must be the client slug (lowercase, hyphens)")
    if platform not in PLATFORMS:
        raise ValueError(f"platform must be one of {PLATFORMS}")
    if link and not re.match(r"^https?://", link):
        raise ValueError("link must be an http(s) URL")
    for field, text in (("evidence", evidence), ("suggested_action", suggested_action), ("action_taken", action_taken)):
        if text and re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text):
            raise ValueError(f"{field} looks like it contains an email address; alerts must not carry lead PII")

    return {
        "alert_id": new_alert_id(),
        "alert_code": code,
        "severity": sev,
        "client": client,
        "platform": platform,
        "campaign": campaign,
        "title": title or spec["title"],
        "metric": metric,
        "value": value,
        "threshold": threshold,
        "evidence": evidence,
        "action_taken": action_taken or "none",
        "suggested_action": suggested_action,
        "link": link,
        "source_agent": source_agent or spec.get("source"),
        "client_visible": bool(spec.get("client_visible", True)),
        "dedupe_key": "|".join([code, client, platform, campaign or "-"]),
        "detected_at": detected_at or datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def send(alert: Dict, url: str, secret: str) -> Dict:
    req = urllib.request.Request(url, data=json.dumps(alert).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "X-Alert-Secret": secret,
                                          "User-Agent": "astoundz-alerts/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            body = r.read().decode() or "{}"
            try:
                return json.loads(body)
            except json.JSONDecodeError:
                return {"status": r.status, "body": body[:200]}
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"alert router returned HTTP {e.code}: {e.read().decode(errors='replace')[:300]}") from None


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--code", required=True)
    p.add_argument("--client", required=True, help="client slug")
    p.add_argument("--platform", default="multi", choices=PLATFORMS)
    p.add_argument("--severity", help="override, only where the catalog allows it")
    for f in ("title", "campaign", "metric", "value", "threshold", "evidence", "action-taken",
              "suggested-action", "link", "source-agent", "detected-at"):
        p.add_argument(f"--{f}")
    p.add_argument("--dry-run", action="store_true", help="print the payload and do not send")
    a = p.parse_args(argv)

    try:
        alert = build_alert(load_catalog(), a.code, a.client, a.platform, a.severity, a.title, a.campaign, a.metric,
                            a.value, a.threshold, a.evidence, a.action_taken, a.suggested_action, a.link,
                            a.source_agent, a.detected_at)
    except (ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    if a.dry_run:
        print(json.dumps(alert, indent=2))
        return 0

    url, secret = os.environ.get("ALERTS_WEBHOOK_URL"), os.environ.get("ALERTS_WEBHOOK_SECRET")
    if not url or not secret:
        print("error: set ALERTS_WEBHOOK_URL and ALERTS_WEBHOOK_SECRET (or use --dry-run)", file=sys.stderr)
        return 2
    try:
        result = send(alert, url, secret)
    except (RuntimeError, urllib.error.URLError) as e:
        print(f"error: {e}", file=sys.stderr)
        print(json.dumps(alert))  # so the caller can log it or retry
        return 1
    print(json.dumps({"sent": True, "alert_id": alert["alert_id"], "router": result}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
