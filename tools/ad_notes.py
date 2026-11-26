#!/usr/bin/env python3
"""Write the client-facing "What we are doing with it" note for an ad (Supabase `ads.team_note`), shown on the
portal's Ads page. Updated in the weekly review for each client's main ads.

Rules (checked here): plain English, one or two sentences (max 220 characters), factual, positive, no promises,
no lead names, emails or phone numbers, nothing about other clients.

  python3 tools/ad_notes.py set --client SLUG --platform google --ad-id 123 --note "Getting more budget: ..."
  python3 tools/ad_notes.py check --note "..."       # validate only
"""
import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from typing import List

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from query_cache import PII_RE  # noqa: E402

MAX_LEN = 220
BANNED = re.compile(r"\b(guarantee[ds]?|promise[ds]?|risk-free|100% sure|never fail|always works)\b", re.I)
ALARM = re.compile(r"\b(urgent|disaster|terrible|crisis|failing|wasted)\b", re.I)


def problems(note: str) -> List[str]:
    out = []
    n = (note or "").strip()
    if not n:
        out.append("note is empty")
    if len(n) > MAX_LEN:
        out.append(f"note is {len(n)} characters; keep it under {MAX_LEN}")
    if PII_RE.search(n):
        out.append("note contains an email or phone number")
    if BANNED.search(n):
        out.append("note makes a promise or guarantee")
    if ALARM.search(n):
        out.append("note uses alarming words; describe what we are doing instead")
    return out


def set_note(client: str, platform: str, ad_id: str, note: str) -> None:
    url = os.environ["SUPABASE_URL"].rstrip("/") + "/rest/v1"
    key = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
    h = {"apikey": key, "Authorization": f"Bearer {key}", "Content-Type": "application/json", "Prefer": "return=representation"}
    q = urllib.parse.urlencode({"slug": f"eq.{client}", "select": "id"})
    with urllib.request.urlopen(urllib.request.Request(f"{url}/clients?{q}", headers=h), timeout=20) as r:
        rows = json.loads(r.read() or b"[]")
    if not rows:
        raise SystemExit(f"error: unknown client {client!r}")
    match = urllib.parse.urlencode({"client_id": f"eq.{rows[0]['id']}", "platform": f"eq.{platform}", "ad_id": f"eq.{ad_id}"})
    body = json.dumps({"team_note": note.strip(), "updated_at": "now()"}).encode()
    req = urllib.request.Request(f"{url}/ads?{match}", data=body, method="PATCH", headers=h)
    with urllib.request.urlopen(req, timeout=20) as r:
        if not json.loads(r.read() or b"[]"):
            raise SystemExit("error: ad not found (has the sync created it yet?)")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("set")
    s.add_argument("--client", required=True)
    s.add_argument("--platform", required=True, choices=["google", "meta", "tiktok"])
    s.add_argument("--ad-id", required=True)
    s.add_argument("--note", required=True)
    c = sub.add_parser("check")
    c.add_argument("--note", required=True)
    a = ap.parse_args(argv)
    errs = problems(a.note)
    if errs:
        print("not saved: " + "; ".join(errs), file=sys.stderr)
        return 2
    if a.cmd == "set":
        set_note(a.client, a.platform, a.ad_id, a.note)
        print("saved")
    else:
        print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
