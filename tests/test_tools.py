import os
import sys
from datetime import date

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

import bandit  # noqa: E402
import pacing  # noqa: E402
import wp_landing  # noqa: E402


# ------------------------------------------------------------------ pacing

def test_pacing_on_track():
    # 15 days elapsed, spent exactly half of a 30-day month plan
    r = pacing.forecast(plan=3000, spent=1500, current_daily=100, today=date(2026, 11, 16))
    assert r["status"] == "ON_TRACK"
    assert r["recommended_daily_budget"] == pytest.approx(100, abs=0.01)
    assert r["needs_approval_for_ideal"] is False


def test_pacing_underpacing_is_limited_to_20_percent():
    r = pacing.forecast(plan=3000, spent=600, current_daily=40, today=date(2026, 11, 16))
    assert r["status"] == "UNDERPACING"
    assert r["recommended_daily_budget"] == pytest.approx(48, abs=0.01)  # +20% max
    assert r["needs_approval_for_ideal"] is True


def test_pacing_never_exceeds_cap():
    r = pacing.forecast(plan=3000, cap=3000, spent=2950, current_daily=200, today=date(2026, 11, 30))
    assert r["recommended_daily_budget"] <= 50.0 + 1e-9


def test_pacing_cap_reached():
    r = pacing.forecast(plan=3000, spent=3000, current_daily=100, today=date(2026, 11, 20))
    assert r["status"] == "CAP_REACHED"
    assert r["recommended_daily_budget"] == 0


def test_pacing_rejects_cap_below_plan():
    with pytest.raises(ValueError):
        pacing.forecast(plan=3000, cap=2000, spent=0, current_daily=100, today=date(2026, 11, 1))


# ------------------------------------------------------------------ bandit

def test_bandit_prefers_clear_winner():
    variants = bandit.parse_variants("a:10:1000,b:60:1000,c:12:1000")
    r = bandit.run(variants, budget=100, seed=7)
    rows = {v["name"]: v for v in r["variants"]}
    assert rows["b"]["decision"] == "WINNER"
    assert rows["b"]["share"] > rows["a"]["share"]
    assert sum(v["budget"] for v in r["variants"]) == pytest.approx(100, abs=0.05)


def test_bandit_keeps_floor_for_immature_variants():
    variants = bandit.parse_variants("a:1:50,b:5:50,c:2:50")
    r = bandit.run(variants, min_share=0.1, seed=1)
    assert all(v["decision"] == "KEEP" for v in r["variants"])
    assert all(v["share"] >= 0.1 - 1e-9 for v in r["variants"])


def test_bandit_validation():
    with pytest.raises(ValueError):
        bandit.run([{"name": "a", "successes": 5, "trials": 3}, {"name": "b", "successes": 1, "trials": 3}])


# ------------------------------------------------------------------ wordpress

TEMPLATE = (
    '[et_pb_section][et_pb_text]<h1>{{TITLE}}</h1><p>{{SUBTITLE}}</p>[/et_pb_text]'
    '[et_pb_button button_text="{{CTA_TEXT}}" button_url="{{CTA_URL}}"][/et_pb_button]'
    '[et_pb_image src="{{HERO_IMAGE_URL}}"][/et_pb_image]<p>{{TITLE}}</p>[/et_pb_section]'
)


def test_find_placeholders_unique_in_order():
    assert wp_landing.find_placeholders(TEMPLATE) == ["TITLE", "SUBTITLE", "CTA_TEXT", "CTA_URL", "HERO_IMAGE_URL"]


def test_fill_reports_missing():
    _, missing, _ = wp_landing.fill_template(TEMPLATE, {"TITLE": "x"})
    assert "SUBTITLE" in missing and "CTA_URL" in missing


def test_fill_escapes_shortcode_breakers():
    values = {
        "TITLE": 'Roofing "Pros" [sale] & more',
        "SUBTITLE": "<script>alert(1)</script>",
        "CTA_TEXT": 'Get "Quote"',
        "CTA_URL": "https://example.com/?a=1",
        "HERO_IMAGE_URL": "https://example.com/hero.jpg",
    }
    out, missing, unused = wp_landing.fill_template(TEMPLATE, values)
    assert not missing and not unused
    assert "<script>" not in out
    assert "[sale]" not in out and "&#91;sale&#93;" in out
    assert 'button_text="Get &quot;Quote&quot;"' in out
    assert "{{" not in out


def test_url_values_must_be_http():
    with pytest.raises(ValueError):
        wp_landing.escape_value("CTA_URL", "javascript:alert(1)")


def test_slug_validation():
    assert wp_landing.validate_slug("lp-roofing-houston") == "lp-roofing-houston"
    with pytest.raises(ValueError):
        wp_landing.validate_slug("LP Roofing!")
