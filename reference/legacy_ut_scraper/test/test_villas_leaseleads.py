#!/usr/bin/env python3
"""Offline check for the villas_wp backend's LeaseLeads parser.

Runs extractors/dom_extract.js villas_wp against test/fixtures/villas_leaseleads.html
(a hand-built copy of the LeaseLeads card markup) and asserts the mapped rows.
Needs node + playwright (same as run.py). Run: python3 test/test_villas_leaseleads.py
"""

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent
sys.path.insert(0, str(PARENT))

from run import FIELDS, PROPERTY_FIELDS, node_path, run_dom_extractor  # noqa: E402


def main():
    url = (HERE / "fixtures" / "villas_leaseleads.html").as_uri()
    res = run_dom_extractor("villas_wp", url, node_path())
    assert res["status"] == "ok", res["status"]
    rows = {r["unit_or_floorplan_label"]: r for r in res["rows"]}
    assert list(rows) == ["B1", "Studio S1", "B7 Loft"], list(rows)

    unit_fields = set(FIELDS) - set(PROPERTY_FIELDS)
    for r in rows.values():
        missing = unit_fields - set(r)
        assert not missing, missing

    b1 = rows["B1"]
    # lowest term wins; the other price is kept as a range note
    assert (b1["beds"], b1["baths"], b1["sqft"]) == ("2", "1", "804"), b1
    assert (b1["base_rent"], b1["total_price_with_mandatory_fees"], b1["price_basis"]) == (985, 1000, "total"), b1
    assert b1["price_status"] == "listed"
    assert "advertised range $1000-$1160" in b1["availability"], b1["availability"]
    assert "Roommate Matching Only Remaining" in b1["availability"]
    assert b1["layout_image_url"] == "https://example.com/b1.png"
    assert b1["concessions_type"] == "waived_fee", b1  # sitewide announcement only

    s1 = rows["Studio S1"]
    assert (s1["beds"], s1["sqft"], s1["total_price_with_mandatory_fees"]) == ("0", "467", 1125), s1
    assert s1["concessions_raw"].startswith("Fill The Unit Special"), s1
    assert s1["concessions_type"] == "other", s1  # card special typed before sitewide waiver

    b7 = rows["B7 Loft"]
    assert (b7["beds"], b7["baths"], b7["sqft"]) == ("3", "2", "1219"), b7
    assert b7["availability"] == "Sold Out" and b7["price_status"] == "not_publicly_listed", b7
    assert b7["base_rent"] == "" and b7["total_price_with_mandatory_fees"] == "", b7

    print(f"ok: {len(rows)} rows")
    print(json.dumps(res["rows"][0]))


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        sys.exit(f"extractor failed: {e}")
