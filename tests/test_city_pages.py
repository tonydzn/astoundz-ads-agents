import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

import city_pages  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
EXAMPLE = os.path.join(ROOT, "clients", "_template", "city-pages", "cities-example.csv")
CLIENT = {"name": "Bayou City Roofing", "website": "https://bayoucityroofing.com", "telephone": "+1-713-555-0100",
          "business_type": "RoofingContractor"}


def good_row(city="Katy", slug="katy", intro=None, note=None):
    r = city_pages.load(EXAMPLE)[0]
    r.update(city=city, slug=slug)
    if intro:
        r["intro"] = intro
    if note:
        r["local_note"] = note
    return r


def test_example_passes_the_gate():
    assert city_pages.check(city_pages.load(EXAMPLE)) == {"katy": []}


def test_swapped_city_name_fails_as_too_similar():
    a = good_row()
    b = dict(good_row(city="Cypress", slug="cypress"), review_quote="Fast, clean work on our roof.", review_name="Tom R.")
    problems = city_pages.check([a, b])
    assert any("too similar" in p for p in problems["cypress"])


def test_thin_page_and_claims_fail():
    r = good_row()
    r.update(intro="Best in Katy roofers.", neighborhoods="", jobs_completed="", recent_project="", review_quote="")
    p = city_pages.check([r])["katy"]
    assert any("intro under" in x for x in p)
    assert any("local proof" in x for x in p)
    assert any("can't prove" in x for x in p)


def test_pii_and_bad_numbers_fail():
    r = good_row()
    r.update(recent_project="Call Linda at (713) 555-0142 for details.", jobs_completed="about 60")
    p = city_pages.check([r])["katy"]
    assert any("email or phone" in x for x in p) and any("whole number" in x for x in p)


def test_build_values_schema_and_links(tmp_path):
    rows = city_pages.load(EXAMPLE) + [good_row(city="Cypress", slug="cypress",
        intro=" ".join(["Cypress"] + ["families in older ranch homes near the Cypress Creek floodplain ask us about leaks after storms"] * 4),
        note="Older Cypress homes often have two roof layers, and county rules ask for a tear-off before new shingles go on, which we include in every estimate.")]
    made = city_pages.build(rows, "Roof Repair", CLIENT, "https://bayoucityroofing.com/roof-repair/", str(tmp_path))
    import json
    v = json.load(open(made[0]["values"]))
    assert v["H1"] == "Roof Repair in Katy, TX" and v["NEARBY_1_URL"] == "https://bayoucityroofing.com/roof-repair/cypress/"
    assert len(v["SEO_TITLE"]) <= 60 and len(v["META_DESCRIPTION"]) <= 158
    s = json.load(open(made[0]["schema"]))
    assert s["@graph"][0]["areaServed"]["name"] == "Katy" and "aggregateRating" not in json.dumps(s)
