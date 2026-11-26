#!/usr/bin/env python3
"""City pages at scale ("[service] in [city]") for local-service clients, built on A19's WordPress templates.

Adapted for Astoundz from the programmatic-seo skill of coreyhaines31/marketingskills (MIT, see
third_party/marketingskills/NOTICE.md). Core rule kept from it: every page must carry real local value,
never a template with the city name swapped. This tool refuses pages that don't.

Input: a CSV with one row per city (see playbooks/city-pages.md for every column), e.g.
  city,state,slug,intro,local_note,neighborhoods,jobs_completed,recent_project,review_quote,review_name,drive_minutes,zip_codes

Commands:
  check  --data cities.csv                                   Quality gate report; exit 1 if any page fails
  build  --data cities.csv --client-json client.json --service "Roof Repair" --hub-url URL --out DIR
                                                             Write <slug>.values.json + <slug>.schema.json per city
  create --data cities.csv --client-json client.json --service "Roof Repair" --hub-url URL
         --template-id ID --parent-id ID [--limit 10]        Create WordPress DRAFTS (noindex) through tools/wp_landing.py

Pages are always created as noindex drafts. Publishing and indexing happen only after QA (A12) and the manager's
approval, in batches of at most 10 per week (see the city-pages skill). Stdlib only.
"""
import argparse
import csv
import json
import os
import re
import sys
from typing import Dict, List, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from query_cache import PII_RE  # noqa: E402

REQUIRED = ("city", "state", "slug", "intro", "local_note")
# Local proof: each page needs at least MIN_PROOF of these, so no two pages are the same page with a new city name.
PROOF_FIELDS = ("neighborhoods", "jobs_completed", "recent_project", "review_quote", "drive_minutes", "zip_codes")
MIN_PROOF = 3
MIN_INTRO_WORDS, MIN_NOTE_WORDS = 40, 25
MAX_SIMILARITY = 0.5          # word-trigram Jaccard between any two pages' intro + local note
MAX_PAGES_PER_BATCH = 10
BANNED = re.compile(r"\b(guarantee[ds]?|#1|number one|best in (town|the city|[A-Z][a-z]+)|cheapest|lowest price)\b", re.I)


def load(path: str) -> List[Dict[str, str]]:
    with open(path, newline="") as f:
        return [{k.strip(): (v or "").strip() for k, v in row.items()} for row in csv.DictReader(f)]


def _shingles(text: str) -> set:
    w = re.findall(r"[a-z0-9']+", text.lower())
    return {" ".join(w[i:i + 3]) for i in range(len(w) - 2)}


def similarity(a: str, b: str) -> float:
    x, y = _shingles(a), _shingles(b)
    return len(x & y) / len(x | y) if x and y else 0.0


def check(rows: List[Dict[str, str]]) -> Dict[str, List[str]]:
    """Problems per slug (empty list = page passes)."""
    out: Dict[str, List[str]] = {}
    slugs = [r.get("slug", "") for r in rows]
    for r in rows:
        slug = r.get("slug") or f"(row for {r.get('city', '?')})"
        p: List[str] = []
        for f in REQUIRED:
            if not r.get(f):
                p.append(f"missing {f}")
        if r.get("slug") and not re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", r["slug"]):
            p.append("slug must be lowercase letters, numbers and hyphens")
        if slugs.count(r.get("slug")) > 1:
            p.append("duplicate slug (two pages would target the same city)")
        if len(r.get("intro", "").split()) < MIN_INTRO_WORDS:
            p.append(f"intro under {MIN_INTRO_WORDS} words")
        if len(r.get("local_note", "").split()) < MIN_NOTE_WORDS:
            p.append(f"local note under {MIN_NOTE_WORDS} words (local conditions, permits, HOAs, weather, housing stock)")
        proof = [f for f in PROOF_FIELDS if r.get(f)]
        if len(proof) < MIN_PROOF:
            p.append(f"only {len(proof)} local proof fields ({', '.join(proof) or 'none'}); need {MIN_PROOF} of {', '.join(PROOF_FIELDS)}")
        if r.get("neighborhoods") and len([n for n in r["neighborhoods"].split(";") if n.strip()]) < 3:
            p.append("neighborhoods: list at least 3, separated by ';'")
        if r.get("review_quote") and not r.get("review_name"):
            p.append("review_quote needs review_name (first name + last initial, with the customer's permission)")
        if r.get("jobs_completed") and not r["jobs_completed"].isdigit():
            p.append("jobs_completed must be a whole number from the client's records")
        text = " ".join(r.get(f, "") for f in ("intro", "local_note", "recent_project", "review_quote"))
        if PII_RE.search(text):
            p.append("contains an email or phone number (the business phone comes from the template)")
        if BANNED.search(text):
            p.append("uses a claim we can't prove (guaranteed, #1, best in…, cheapest)")
        out[slug] = p
    # near-duplicate pages
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            s = similarity(a.get("intro", "") + " " + a.get("local_note", ""), b.get("intro", "") + " " + b.get("local_note", ""))
            if s > MAX_SIMILARITY:
                for x, y in ((a, b), (b, a)):
                    out.setdefault(x.get("slug", "?"), []).append(f"too similar to {y.get('slug')} ({s:.0%} shared phrasing)")
        rv = a.get("review_quote")
        if rv and any(rv == b.get("review_quote") for b in rows[i + 1:]):
            out.setdefault(a.get("slug", "?"), []).append("same review used on another page")
    return out


def nearby(rows: List[Dict[str, str]], idx: int, hub_url: str, n: int = 3) -> List[Tuple[str, str]]:
    """Up to n other cities to cross-link (next ones in the list, wrapping), so no page is an orphan."""
    others = rows[idx + 1:] + rows[:idx]
    return [(o["city"], hub_url.rstrip("/") + "/" + o["slug"] + "/") for o in others[:n]]


def values_for(r: Dict[str, str], service: str, client: Dict, links: List[Tuple[str, str]]) -> Dict[str, str]:
    city, state = r["city"], r["state"]
    hoods = [n.strip() for n in r.get("neighborhoods", "").split(";") if n.strip()]
    v = {
        "SERVICE": service, "CITY": city, "STATE": state,
        "H1": f"{service} in {city}, {state}",
        "SEO_TITLE": f"{service} in {city}, {state} | {client['name']}"[:60],
        "META_DESCRIPTION": (f"{service} in {city}, {state} by {client['name']}. "
                             + (f"{r['jobs_completed']} local jobs completed. " if r.get("jobs_completed") else "")
                             + "Free inspection and a written estimate.")[:158],
        "INTRO": r["intro"], "LOCAL_NOTE": r["local_note"],
        "NEIGHBORHOODS": ", ".join(hoods) if hoods else f"all of {city}",
        "JOBS_COMPLETED": r.get("jobs_completed") or "",
        "RECENT_PROJECT": r.get("recent_project") or "",
        "REVIEW_QUOTE": r.get("review_quote") or "", "REVIEW_NAME": r.get("review_name") or "",
        "DRIVE_TIME": f"About {r['drive_minutes']} minutes from our shop" if r.get("drive_minutes") else "",
        "ZIP_CODES": r.get("zip_codes", "").replace(";", ", "),
    }
    for i, (name, url) in enumerate(links, 1):
        v[f"NEARBY_{i}_NAME"] = name
        v[f"NEARBY_{i}_URL"] = url
    # Templates hide empty optional sections (Divi conditional display on empty text); never invent a value.
    return v


def schema_for(r: Dict[str, str], service: str, client: Dict, page_url: str) -> Dict:
    biz = {"@type": client.get("business_type", "HomeAndConstructionBusiness"), "name": client["name"], "url": client["website"]}
    if client.get("telephone"):
        biz["telephone"] = client["telephone"]
    data = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "Service", "name": f"{service} in {r['city']}, {r['state']}", "serviceType": service, "url": page_url,
             "provider": biz,
             "areaServed": {"@type": "City", "name": r["city"],
                            "containedInPlace": {"@type": "State", "name": r["state"]}}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": client["website"]},
                {"@type": "ListItem", "position": 2, "name": service, "item": page_url.rsplit("/", 2)[0] + "/"},
                {"@type": "ListItem", "position": 3, "name": r["city"], "item": page_url}]},
        ],
    }
    # No AggregateRating: Google ignores self-serving review markup for local businesses on their own site.
    return data


def build(rows, service, client, hub_url, out_dir) -> List[Dict]:
    os.makedirs(out_dir, exist_ok=True)
    made = []
    for i, r in enumerate(rows):
        url = hub_url.rstrip("/") + "/" + r["slug"] + "/"
        vals = values_for(r, service, client, nearby(rows, i, hub_url))
        sch = schema_for(r, service, client, url)
        vp, sp = os.path.join(out_dir, r["slug"] + ".values.json"), os.path.join(out_dir, r["slug"] + ".schema.json")
        json.dump(vals, open(vp, "w"), indent=2)
        json.dump(sch, open(sp, "w"), indent=2)
        made.append({"slug": r["slug"], "url": url, "values": vp, "schema": sp, "title": vals["H1"]})
    return made


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("check", "build", "create"):
        s = sub.add_parser(name)
        s.add_argument("--data", required=True)
        if name != "check":
            s.add_argument("--client-json", required=True, help='{"name": "...", "website": "https://...", "telephone": "...", "business_type": "RoofingContractor"}')
            s.add_argument("--service", required=True)
            s.add_argument("--hub-url", required=True, help="URL of the service hub page, e.g. https://site.com/roof-repair/")
        if name == "build":
            s.add_argument("--out", required=True)
        if name == "create":
            s.add_argument("--template-id", type=int, required=True)
            s.add_argument("--parent-id", type=int, required=True, help="the hub page (an A19 page)")
            s.add_argument("--limit", type=int, default=MAX_PAGES_PER_BATCH)
    a = ap.parse_args(argv)
    rows = load(a.data)
    problems = check(rows)
    bad = {k: v for k, v in problems.items() if v}
    for slug, ps in problems.items():
        print(f"{'FAIL' if ps else 'ok  '} {slug}" + ("".join(f"\n       - {x}" for x in ps)))
    if a.cmd == "check" or bad:
        print(f"\n{len(rows) - len(bad)} of {len(rows)} pages pass the quality gate.")
        return 1 if bad else 0
    client = json.load(open(a.client_json))
    if a.cmd == "build":
        print(json.dumps(build(rows, a.service, client, a.hub_url, a.out), indent=2))
        return 0
    limit = min(a.limit, MAX_PAGES_PER_BATCH)
    import tempfile
    import wp_landing
    made = build(rows[:limit], a.service, client, a.hub_url, tempfile.mkdtemp(prefix="city-pages-"))
    for m in made:
        rc = wp_landing.main(["create", "--template-id", str(a.template_id), "--values", m["values"], "--title", m["title"],
                              "--slug", m["slug"], "--parent-id", str(a.parent_id), "--schema", m["schema"]])
        if rc:
            return rc
    print(f"Created {len(made)} draft page(s), noindex. Next: QA (A12), manager approval, then publish + index in batches.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
