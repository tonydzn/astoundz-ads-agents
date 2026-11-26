import json
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

import send_alert  # noqa: E402

CATALOG = send_alert.load_catalog()


def test_catalog_has_campaign_and_assistant_alerts_plus_test_code():
    codes = sorted(CATALOG["alerts"])
    assert codes[0] == "AL-00"
    assert codes[1:] == [f"AL-{i:02d}" for i in range(1, 29)]


def test_catalog_severities_are_valid():
    valid = set(CATALOG["severities"])
    for code, spec in CATALOG["alerts"].items():
        assert spec["severity"] in valid, code
        for s in spec.get("severity_options", []):
            assert s in valid, code
        if "severity_options" in spec:
            assert spec["severity"] in spec["severity_options"], code


def test_operational_alerts_are_internal_only():
    for code in ("AL-00", "AL-23", "AL-24", "AL-25", "AL-26", "AL-27", "AL-28"):
        assert CATALOG["alerts"][code]["client_visible"] is False


def test_build_alert_defaults():
    a = send_alert.build_alert(CATALOG, "AL-05", "acme", platform="meta", value="0")
    assert a["severity"] == "P1"
    assert a["title"] == "Zero conversions in 24h"
    assert a["client_visible"] is True
    assert a["dedupe_key"] == "AL-05|acme|meta|-"
    assert re.match(r"^[A-Z2-9]{5}$", a["alert_id"])
    assert not set("01OI") & set(a["alert_id"])


def test_severity_override_only_when_allowed():
    assert send_alert.build_alert(CATALOG, "AL-11", "acme", severity="P1")["severity"] == "P1"
    with pytest.raises(ValueError):
        send_alert.build_alert(CATALOG, "AL-05", "acme", severity="P3")


def test_rejects_unknown_code_bad_client_and_pii():
    with pytest.raises(ValueError):
        send_alert.build_alert(CATALOG, "AL-99", "acme")
    with pytest.raises(ValueError):
        send_alert.build_alert(CATALOG, "AL-05", "Acme Corp")
    with pytest.raises(ValueError):
        send_alert.build_alert(CATALOG, "AL-18", "acme", evidence="lead john@example.com missing")


def test_dry_run_prints_valid_json(capsys):
    rc = send_alert.main(["--code", "AL-00", "--client", "acme", "--dry-run"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["alert_code"] == "AL-00" and payload["client_visible"] is False
