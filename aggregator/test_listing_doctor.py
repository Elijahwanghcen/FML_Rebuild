#!/usr/bin/env python3
"""Listing Doctor regressions.

Entrata "Total Monthly Leasing Price" (1883 at Cameron) stays a total, and a
base-rent card is unchanged. North 40's RentCafe capture is read from a
repo-relative chrome_pages path, including when the config still says
/Users/elijahwangchen/FML_rebuild/...
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import listing_adapters as LA  # noqa: E402
from listing_post import is_checked_in_chrome_page, resolve_repo_file, saved_html_banned  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RUNNER = Path(__file__).resolve().parent / "fixtures" / "run_entrata_html.js"
JSDOM_CANDIDATES = (
    os.environ.get("FML_JSDOM_PATH"),
    "/tmp/fml-jsdom/node_modules",
)


def _jsdom_path():
    for p in JSDOM_CANDIDATES:
        if p and (Path(p) / "jsdom").is_dir():
            return p
    dest = "/tmp/fml-jsdom"
    subprocess.check_call(["npm", "install", "--prefix", dest, "jsdom@25", "--silent"])
    return dest + "/node_modules"


def entrata_rows(html, url="https://www.1883atx.com/austin/1883-at-cameron/student/"):
    with tempfile.TemporaryDirectory() as td:
        page = Path(td) / "page.html"
        page.write_text(html)
        env = {k: v for k, v in os.environ.items() if k != "NODE_OPTIONS"}
        env["NODE_PATH"] = _jsdom_path()
        out = subprocess.check_output(["node", str(RUNNER), str(page), url], env=env, text=True)
    return json.loads(out)


TMLP = """<!DOCTYPE html><html><body>
<ul>
<li class="unit-item floorplan-item floorplan-item-3644">
  <div class="carousel-image"><img src="https://medialibrarycfo.entrata.com/100370/a1.jpg" alt="A1 plan"></div>
  <a data-floorplan-id="3644"></a>
  <span class="unit-title-text">A1</span>
  <span class="unit-bed-bath">1 Bed, 1 Bath, 529&nbsp;SqFt</span>
  <span class="unit-floor-plan-count">1 Space Option Available</span>
  <span class="pp-tmlp-pricing-row">Total Monthly Leasing Price <span>$1,729</span></span>
  <span class="lease-term-name">Lease term: 2027-2028 (08/21/2027 - 07/31/2028)</span>
  <form action="https://www.1883atx.com/floorplans/austin-TX/1883-at-cameron/a1-3644-10/"></form>
</li>
<li class="unit-item floorplan-item floorplan-item-3644">
  <span class="unit-title-text">A1</span>
  <a data-floorplan-id="3644"></a>
  <span class="unit-bed-bath">1 Bed, 1 Bath, 529 SqFt</span>
  <span class="pp-tmlp-pricing-row">Total Monthly Leasing Price <span>$1,729</span></span>
</li>
<li class="unit-item floorplan-item floorplan-item-3645">
  <div class="carousel-image"><img src="https://medialibrarycfo.entrata.com/100370/a2.jpg"></div>
  <a data-floorplan-id="3645"></a>
  <span class="unit-title-text">A2</span>
  <span class="unit-bed-bath">1 Bed, 1 Bath, 698 SqFt</span>
  <span class="unit-floor-plan">2 Space Options Available</span>
  <span class="pp-tmlp-pricing-row">Total Monthly Leasing Price <span>$949</span></span>
  <span class="lease-term-name">Lease term: 2027-2028 (08/21/2027 - 07/31/2028)</span>
  <form action="https://www.1883atx.com/floorplans/austin-TX/1883-at-cameron/a2-3645-10/"></form>
</li>
<li class="unit-item floorplan-item floorplan-item-9">
  <span class="unit-title-text">D1</span>
  <a data-floorplan-id="9"></a>
  <span class="unit-bed-bath">1 Bed, 1 Bath, 500 SqFt</span>
  <span class="unit-price"><span class="fee-transparency-text">$1,100</span></span>
  <span class="lease-term-name">12 Month</span>
</li>
<li class="floorplan-item floorplan-item-3644">
  <div class="fp-title">A1</div>
  <a data-floorplan-id="3644"></a>
  <span class="fp-bed-bath">1 Bed, 1 Bath</span>
  <span class="fp-sqft">529 SqFt</span>
  <span class="pp-tmlp-pricing-row">Total Monthly Leasing Price <span>$9,999</span></span>
</li>
<li class="unit-item floorplan-item fav-floorplan-item-3645 is-hidden">
  <span class="unit-title-text">A2</span>
  <a data-floorplan-id="3645"></a>
  <span class="unit-bed-bath">1 Bed, 1 Bath, 698 SqFt</span>
  <span class="pp-tmlp-pricing-row">Total Monthly Leasing Price <span>$1</span></span>
</li>
</ul>
</body></html>"""

BASE_CARD = """<!DOCTYPE html><html><body>
<div class="fp-card">
  <div class="fp-title">B1</div>
  <div class="fp-col bed-bath">2 Bed, 2 Bath, 900 SqFt</div>
  <img src="https://example.com/b1.jpg">
  <div class="fp-options-table">
    <div class="option-row">
      <div class="rent"><span class="fee-transparency-text">$1,200</span></div>
      <div class="lease-term-name">12 Month</div>
    </div>
  </div>
</div>
<li class="floorplan-item">Studio Style 1 Studio, 1 Bath - $2,459 Lease term: 12 Month (08/01 - 07/31)</li>
</body></html>"""

INLINE = """<!DOCTYPE html><html><body>
<li class="floorplan-item">Studio Style 1 Studio, 1 Bath - $2,459 Lease term: 12 Month (08/01 - 07/31)</li>
</body></html>"""


def test_total_monthly_leasing_price_is_a_priced_total():
    parsed = entrata_rows(TMLP)
    assert parsed["variant"] == "C"
    by = {r["unit_or_floorplan_label"]: r for r in parsed["rows"]}
    assert set(by) == {"A1", "A2", "D1"}  # the second A1 card is the same floorplan id
    a1 = by["A1"]
    assert a1["beds"] == "1" and a1["baths"] == "1" and a1["sqft"] == "529"
    assert a1["base_rent"] == "" and a1["total_price_with_mandatory_fees"] == 1729
    assert a1["price_basis"] == "total" and a1["price_status"] == "listed"
    assert "2027-2028" in a1["availability"]
    assert a1["layout_image_url"].endswith("/a1.jpg")
    assert a1["source_url"].endswith("/a1-3644-10/")
    a2 = by["A2"]
    assert a2["sqft"] == "698" and a2["total_price_with_mandatory_fees"] == 949 and a2["base_rent"] == ""
    # standard fee-transparency price on the same card shape stays base rent
    assert by["D1"]["base_rent"] == 1100 and by["D1"]["total_price_with_mandatory_fees"] == ""
    assert by["D1"]["price_basis"] == "base"
    cand = {"backend": "entrata_pp", "url": "https://www.1883atx.com/austin/1883-at-cameron/student/"}
    conv = LA.convert(a1, cand, lambda *a: "per_bed", "student_housing")
    assert conv["name"] == "A1" and conv["beds"] == 1 and conv["baths"] == 1 and conv["sqft"] == 529
    assert conv["price_min"] == 1729 and conv["price_basis"] == "total"
    assert conv["layout_image_url"].endswith("/a1.jpg")
    assert conv["source_url"].endswith("/a1-3644-10/")


def test_base_rent_cards_are_unchanged():
    card = entrata_rows(BASE_CARD)["rows"]
    assert len(card) == 1  # .fp-card wins; the inline floorplan-item is variant C only
    b1 = card[0]
    assert b1["unit_or_floorplan_label"] == "B1"
    assert b1["beds"] == "2" and b1["baths"] == "2" and b1["sqft"] == "900"
    assert b1["base_rent"] == 1200 and b1["total_price_with_mandatory_fees"] == ""
    assert b1["price_basis"] == "base" and b1["price_status"] == "listed"
    assert b1["layout_image_url"] == "https://example.com/b1.jpg"
    inline = entrata_rows(INLINE)["rows"]
    assert len(inline) == 1
    studio = inline[0]
    assert studio["unit_or_floorplan_label"] == "Studio Style 1"
    assert studio["beds"] == "0" and studio["baths"] == "1"
    assert studio["base_rent"] == 2459 and studio["price_basis"] == "base"
    assert studio["total_price_with_mandatory_fees"] == ""
    conv = LA.convert(b1, {"backend": "entrata_pp", "url": "https://example/student/"}, lambda *a: "per_bed", "student_housing")
    assert conv["price_min"] == 1200 and conv["price_basis"] == "base" and conv["base_rent"] == 1200


def test_north40_portable_chrome_page():
    rel = "data/ut_austin/chrome_pages/north-40.html"
    mac = "/Users/elijahwangchen/FML_rebuild/" + rel
    assert (ROOT / rel).is_file()
    assert is_checked_in_chrome_page(rel) and is_checked_in_chrome_page(mac)
    assert not is_checked_in_chrome_page("/tmp/x.html")
    assert not is_checked_in_chrome_page("/Users/elijahwangchen/FML_rebuild/data/ut_austin/raw/north-40/floorplans.html")
    assert not saved_html_banned({"backend": "rentcafe_inline", "params": {"html_files": [rel]}})
    assert not saved_html_banned({"backend": "rentcafe_inline", "params": {"html_files": [mac]}})
    assert saved_html_banned({"backend": "rentcafe_inline", "params": {"html_files": ["/tmp/x.html"]}})
    assert saved_html_banned({"backend": "text_plan_list", "params": {}})
    assert resolve_repo_file(mac) == str(ROOT / rel)
    params = LA._abs_params({"html_files": [mac]})
    assert params["html_files"] == [str(ROOT / rel)]
    rows = LA.rentcafe_inline("https://www.north40apts.com/floorplans", {"html_files": [mac]})
    assert len(rows) == 1
    r = rows[0]
    assert r["unit_or_floorplan_label"] == "North 40 - 2 Bed 1 Bath"
    assert r["beds"] == "2" and r["baths"] == "1" and r["sqft"] == "850"
    assert r["base_rent"] == 899 and r["price_basis"] == "base" and r["price_status"] == "listed"
    assert r["layout_image_url"].startswith("https://resource.rentcafe.com/")
    conv = LA.convert(r, {"backend": "rentcafe_inline", "url": "https://www.north40apts.com/floorplans"},
                      lambda *a: "per_unit", "apartment")
    assert conv["name"] == "North 40 - 2 Bed 1 Bath"
    assert conv["beds"] == 2 and conv["baths"] == 1 and conv["sqft"] == 850 and conv["price_min"] == 899
    cfg = json.loads((ROOT / "data/ut_austin/listing_config.json").read_text())
    pin = next(p for p in cfg["properties"] if p["objectID"] == "north-40")
    assert pin["backend"] == "rentcafe_inline" and pin["extractor_type"] == "http"
    assert pin["params"]["html_files"] == [rel]
    assert not saved_html_banned(pin)


if __name__ == "__main__":
    tests = [v for k, v in list(globals().items()) if k.startswith("test_")]
    failed = 0
    for t in tests:
        try:
            t()
            print("ok", t.__name__)
        except Exception as e:  # noqa: BLE001
            failed += 1
            print("FAIL", t.__name__, repr(e))
    print(f"{len(tests) - failed}/{len(tests)} passed")
    sys.exit(1 if failed else 0)
