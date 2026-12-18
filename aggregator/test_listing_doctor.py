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


LATITUDE_CARDS = """<!DOCTYPE html><html><body>
<div class="featured-floorplan-cards">
  <h4 class="featured-floorplan-subtitle">2 Bedroom, 2 Bath</h4>
  <span class="featured-current-price"><span class="woocommerce-Price-amount"><bdi>&#36;1,089</bdi></span></span>
</div>
<div class="floorplan-cards ">
  <img src="https://latitude-champaign.com/wp-content/uploads/sites/57/2026/08/Latitude-4x4-3D-for-Print-1.png" alt="4 Bedroom, 4 Bath" class="floorplan-image">
  <h2 class="floorplan-title">4 Bedroom, 4 Bath*</h2>
  <span class="detail-item bed-count">4 Bed</span>
  <span class="detail-item bath-count">4 Bath</span>
  <div class="price-section"><span class="current-price"><span class="woocommerce-Price-amount"><bdi>&#36;969</bdi></span> <span class="per-installment">per installment</span></span></div>
  <p class="fp-card-term-date">2027-28 Academic Year</p>
</div>
<div class="floorplan-cards featured-card">
  <img class="floorplan-image" src="https://latitude-champaign.com/wp-content/uploads/sites/57/2026/08/Latitude-2x2-3D-for-Print-1.png">
  <h2 class="floorplan-title">2 Bedroom, 2 Bath*</h2>
  <span class="bed-count">2 Bed</span><span class="bath-count">2 Bath</span>
  <span class="current-price">&#36;1,089 <span class="per-installment">per installment</span></span>
  <p class="fp-card-term-date">2027-28 Academic Year</p>
</div>
<div class="floorplan-cards">
  <div class="floorplan-cards-header"><img data-src="https://latitude-champaign.com/plan-1x1.png" src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7" class="floorplan-image"></div>
  <h2 class="floorplan-title">1 Bedroom, 1 Bath*</h2>
  <span class="bed-count">1 Bed</span><span class="bath-count">1 Bath</span>
  <span class="current-price">&#36;1,379 per installment</span>
  <p class="fp-card-term-date">2027-28 Academic Year</p>
</div>
<div class="floorplan-cards">
  <img class="floorplan-image" src="https://latitude-champaign.com/plan-xl.png">
  <h2 class="floorplan-title">1 Bedroom, 1 Bath XL*</h2>
  <span class="bed-count">1 Bed</span><span class="bath-count">1 Bath</span>
  <span class="current-price">Contact us for rate</span>
  <p class="fp-card-term-date">2027-28 Academic Year</p>
</div>
</body></html>"""

SPRINGFIELD_PAGE = """<!DOCTYPE html><html><head>
<meta property="og:description" content="Property Layouts 1 Bedroom Unit Floorplan 2 bdrm / 2 bath &#8211; 1st, 2nd and 3rd floor Unit Details">
</head><body>
<p>Unit Floorplan 2 bdrm / 2 bath – 1st, 2nd and 3rd floor</p>
<h2>Property Layouts</h2>
<h4>Unit Floorplan</h4>
<h4>1 bdrm / 1 bath</h4>
<h4>Unit Details</h4>
<p>Make 1010 W Springfield Your Home</p>
<img alt="Bailey Apartments 1010 W Springfield 4-bedroom bedroom" src="https://baileyapartments.com/wp-content/uploads/2021/05/1010-W-Springfield-2-Bedroom_1.png">
</body></html>"""

SPRINGFIELD_PRICED = """<html><body>
1004 W Springfield 1 1 $790 - $875 Available
1006 W Springfield 1 1 $950 - $1,095 Available
1010 W Springfield 3 1.5 $1,530 - $1,800 Available
</body></html>"""

SPRINGFIELD_UNPRICED = """<html><body>
1004 W Springfield 1 1 $790 - $875 Available
1006 W Springfield 1 Efficiency Available
1010 W Springfield 3 1.5 $1,530 - $1,800 Available
</body></html>"""


def _uiuc_pin(object_id):
    cfg = json.loads((ROOT / "data/uiuc/listing_config.json").read_text())
    return next(p for p in cfg["properties"] if p["objectID"] == object_id)


def _with_fetch(pages, fn):
    import http_extractors as HX
    saved, cache = HX.fetch, dict(HX._FETCH_CACHE)
    def fetch(url, timeout=30):
        for needle, html in pages:
            if needle in url:
                return html
        raise AssertionError(url)
    HX.fetch = fetch
    HX._FETCH_CACHE.clear()
    try:
        return fn()
    finally:
        HX.fetch = saved
        HX._FETCH_CACHE.clear()
        HX._FETCH_CACHE.update(cache)


def test_latitude_cards_from_plain_html():
    import tempfile
    pin = _uiuc_pin("latitude")
    assert pin["backend"] == "gogetter_wc_rates" and pin["extractor_type"] == "http"
    assert pin["url"] == "https://latitude-champaign.com/rates-floorplans/"
    assert pin["params"]["html_files"] == ["data/uiuc/chrome_pages/latitude.html"]
    assert not saved_html_banned(pin)
    live = LA.HX.EXTRACTORS["gogetter_wc_rates"](pin["url"], {"html_files": [str(ROOT / pin["params"]["html_files"][0])]})
    assert [r["unit_or_floorplan_label"] for r in live] == [
        "4 Bedroom, 4 Bath", "2 Bedroom, 2 Bath", "1 Bedroom, 1 Bath", "1 Bedroom, 1 Bath XL"]
    assert [r["base_rent"] for r in live] == [969, 1089, 1379, 1529]
    assert all(r["price_status"] == "listed" and r["availability"] == "2027-28 Academic Year" for r in live)
    assert live[0]["layout_image_url"].endswith("/Latitude-4x4-3D-for-Print-1.png")
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
        f.write(LATITUDE_CARDS)
        path = f.name
    rows = LA.HX.EXTRACTORS["gogetter_wc_rates"](pin["url"], {"html_files": [path]})
    by = {r["unit_or_floorplan_label"]: r for r in rows}
    assert set(by) == {"4 Bedroom, 4 Bath", "2 Bedroom, 2 Bath", "1 Bedroom, 1 Bath", "1 Bedroom, 1 Bath XL"}
    four = by["4 Bedroom, 4 Bath"]
    assert four["beds"] == "4" and four["baths"] == "4" and four["base_rent"] == 969
    assert four["price_basis"] == "base" and four["price_status"] == "listed"
    assert four["availability"] == "2027-28 Academic Year"
    assert four["layout_image_url"].endswith("/Latitude-4x4-3D-for-Print-1.png")
    two = by["2 Bedroom, 2 Bath"]
    assert two["beds"] == "2" and two["baths"] == "2" and two["base_rent"] == 1089
    one = by["1 Bedroom, 1 Bath"]
    assert one["base_rent"] == 1379 and one["layout_image_url"].endswith("/plan-1x1.png")
    xl = by["1 Bedroom, 1 Bath XL"]
    assert xl["base_rent"] == "" and xl["price_status"] == "not_publicly_listed"
    assert "Contact us for rate" in xl["availability"]
    conv = LA.convert(four, {"backend": "gogetter_wc_rates", "url": pin["url"]}, lambda *a: "per_bed", "student_housing")
    assert conv["name"] == "4 Bedroom, 4 Bath" and conv["beds"] == 4 and conv["baths"] == 4
    assert conv["price_min"] == 969 and conv["rent_basis"] == "per_bed"


def test_springfield_price_table_wins_and_stale_layout_does_not():
    from listing_adapters_extra import text_rows
    pin = _uiuc_pin("1006-w-springfield-ave")
    assert pin["backend"] == "text_rows" and pin["params"]["no_page_images"] is True
    assert "1010-W-Springfield" in pin["evidence_note"]

    def run(amenities):
        return _with_fetch(
            (("amenities", amenities), ("1006-w-springfield", SPRINGFIELD_PAGE)),
            lambda: text_rows(pin["url"], pin["params"]))

    priced = run(SPRINGFIELD_PRICED)
    assert len(priced) == 1
    r = priced[0]
    assert r["unit_or_floorplan_label"] == "1 Bedroom / 1 Bath"
    assert r["beds"] == "1" and r["baths"] == "1"
    assert r["base_rent"] == 950 and r["price_basis"] == "advertised_range"
    assert "2025-2026" in r["availability"]
    assert "790" not in r["availability"] and "1,530" not in r["availability"]
    conv = LA.convert(r, {"backend": "text_rows", "url": pin["url"]}, lambda *a: "per_unit", "apartment")
    assert conv["price_min"] == 950 and conv["price_max"] == 1095 and conv["rent_basis"] == "per_unit"

    plain = run(SPRINGFIELD_UNPRICED)
    assert len(plain) == 1
    u = plain[0]
    assert u["unit_or_floorplan_label"] == "1 bdrm / 1 bath"
    assert u["beds"] == "1" and u["baths"] == "1" and u["base_rent"] == ""
    assert u["price_status"] == "not_publicly_listed"
    assert "no monthly rent" in u["availability"]
    assert "2 bdrm" not in u["unit_or_floorplan_label"]
    assert "4 bdrm" not in u["unit_or_floorplan_label"] and "1010" not in u["unit_or_floorplan_label"]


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
