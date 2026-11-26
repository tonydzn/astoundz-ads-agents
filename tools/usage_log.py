#!/usr/bin/env python3
"""Record the token use of a Claude Code run in Supabase `llm_usage`, to follow AI cost month by month.

Pipe the JSON result of a headless run into it:
  claude -p "/daily-check" --output-format json | python3 tools/usage_log.py --task daily-check

It reads the usage fields it finds (input/output/cache tokens, total cost) and ignores the rest; the run's text is
never stored. Without SUPABASE_* it prints the record instead. The JSON is echoed to stdout so the run's log is kept.
"""
import argparse
import json
import os
import sys
import urllib.request
from typing import Dict, Optional

FIELDS = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")


def record_from(result: Dict, task: str, component: str = "claude-code") -> Dict:
    usage = result.get("usage") or {}
    rec = {"component": component, "task": task, "model": result.get("model")}
    for f in FIELDS:
        v = usage.get(f)
        rec[f] = int(v) if isinstance(v, (int, float)) else None
    cost = result.get("total_cost_usd", result.get("cost_usd"))
    rec["cost_usd"] = round(float(cost), 4) if isinstance(cost, (int, float)) else None
    return rec


def save(rec: Dict) -> Optional[str]:
    url, key = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not (url and key):
        return None
    req = urllib.request.Request(url.rstrip("/") + "/rest/v1/llm_usage", data=json.dumps(rec).encode(), method="POST",
                                 headers={"apikey": key, "Authorization": f"Bearer {key}",
                                          "Content-Type": "application/json", "Prefer": "return=minimal"})
    urllib.request.urlopen(req, timeout=20).read()
    return "saved"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--task", required=True)
    ap.add_argument("--component", default="claude-code")
    a = ap.parse_args(argv)
    raw = sys.stdin.read()
    sys.stdout.write(raw)
    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        print("\nusage_log: input is not JSON (run claude with --output-format json); nothing recorded", file=sys.stderr)
        return 1
    rec = record_from(result if isinstance(result, dict) else {}, a.task, a.component)
    try:
        status = save(rec)
    except Exception as e:  # noqa: BLE001  logging must never break the routine
        print(f"\nusage_log: could not save ({e})", file=sys.stderr)
        return 0
    if status is None:
        print("\n" + json.dumps({"llm_usage": rec}), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
