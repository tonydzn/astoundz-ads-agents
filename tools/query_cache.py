#!/usr/bin/env python3
"""Same-day cache for ad-platform query results, so a question about the same client, platform and query is
answered from the saved result instead of calling the platform (and re-reading a large raw result) again.

Store a COMPACT result (the rows or summary you actually used, ≤ ~50 rows), not the raw API dump.
Entries expire at the end of the local day (America/Chicago) or after --max-age-hours.
Cache files live in .cache/queries/ (git-ignored). Never store lead names, emails or phone numbers.

  python3 tools/query_cache.py get  --client SLUG --platform google --query "SELECT ..."     # exit 1 on miss
  echo "<compact result>" | python3 tools/query_cache.py put --client SLUG --platform google --query "SELECT ..."
  python3 tools/query_cache.py clear [--client SLUG]
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
from datetime import datetime
from typing import Optional

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None  # type: ignore

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE_DIR = os.environ.get("QUERY_CACHE_DIR", os.path.join(ROOT, ".cache", "queries"))
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
# Emails, and phone numbers written the way people write them: "+1 713 555 0142", "+17135550142", "(713) 555-0142".
# Plain digit runs (campaign IDs, cost_micros) and Google customer IDs (482-119-3307) are allowed.
PII_RE = re.compile(r"[\w.+-]+@[\w-]+\.[a-z]{2,}|\+\d[\d\s().-]{9,16}\d|\(\d{3}\)\s?\d{3}[\s.-]\d{4}", re.I)


def _now() -> datetime:
    return datetime.now(ZoneInfo("America/Chicago")) if ZoneInfo else datetime.now()


def _key(platform: str, query: str) -> str:
    norm = " ".join(query.split()).lower()
    return hashlib.sha256(f"{platform}|{norm}".encode()).hexdigest()[:24]


def _path(client: str, platform: str, query: str) -> str:
    if not SLUG_RE.match(client):
        raise ValueError(f"invalid client slug: {client!r}")
    return os.path.join(CACHE_DIR, client, _now().date().isoformat(), _key(platform, query) + ".json")


def get(client: str, platform: str, query: str, max_age_hours: Optional[float] = None) -> Optional[str]:
    p = _path(client, platform, query)  # today's folder only: yesterday's entries never match
    if not os.path.exists(p):
        return None
    with open(p) as f:
        entry = json.load(f)
    if max_age_hours is not None:
        age = (_now() - datetime.fromisoformat(entry["saved_at"])).total_seconds() / 3600
        if age > max_age_hours:
            return None
    return entry["result"]


def put(client: str, platform: str, query: str, result: str) -> str:
    if PII_RE.search(result):
        raise ValueError("result looks like it contains an email or phone number; store aggregates only")
    p = _path(client, platform, query)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        json.dump({"client": client, "platform": platform, "query": query, "saved_at": _now().isoformat(),
                   "result": result}, f)
    return p


def clear(client: Optional[str] = None) -> None:
    target = os.path.join(CACHE_DIR, client) if client else CACHE_DIR
    if client and not SLUG_RE.match(client):
        raise ValueError(f"invalid client slug: {client!r}")
    shutil.rmtree(target, ignore_errors=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("get", "put"):
        sp = sub.add_parser(name)
        sp.add_argument("--client", required=True)
        sp.add_argument("--platform", required=True, choices=["google", "meta", "tiktok", "ga4"])
        sp.add_argument("--query", required=True)
        if name == "get":
            sp.add_argument("--max-age-hours", type=float)
    sc = sub.add_parser("clear")
    sc.add_argument("--client")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "get":
            r = get(a.client, a.platform, a.query, a.max_age_hours)
            if r is None:
                print("MISS", file=sys.stderr)
                return 1
            print(r)
        elif a.cmd == "put":
            print(put(a.client, a.platform, a.query, sys.stdin.read()))
        else:
            clear(a.client)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
