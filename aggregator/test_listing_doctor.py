#!/usr/bin/env python3
"""Listing Doctor regressions.

Entrata "Total Monthly Leasing Price" (1883 at Cameron) stays a total, and a
base-rent card is unchanged. North 40's RentCafe capture is read from a
repo-relative chrome_pages path, including when the config still says
/Users/elijahwangchen/FML_rebuild/...
"""
import json
import os
import re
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
DECO_PLANS = [
    ("The Irene", "0", "1", "609", 1389, "advertised_from", "1 available", "44274670"),
    ("The Betty Jo", "1", "1", "782", 1629, "advertised_range", "3 available", "44274677"),
    ("The Georgia A", "2", "2", "1015", 1829, "advertised_from", "2 available", "45576159"),
    ("The Georgia", "2", "2", "1003", 1859, "advertised_from", "1 available", "44275464"),
    ("The Dorothy", "1", "1", "1001", 2139, "advertised_from", "2 available", "44274871"),
    ("The Irene A", "1", "1", "674", 1394, "advertised_from", "no unit open", "45576128"),
    ("The Lydia", "1", "2", "1116", 1934, "advertised_range", "no unit open", "44275262"),
    ("The Georgia B", "2", "2", "1106", 1964, "advertised_range", "no unit open", "45576113"),
    ("The Lydia A", "1", "2", "1145", 1984, "advertised_range", "no unit open", "45576156"),
    ("The Lydia B", "1", "2", "1177", 2104, "advertised_range", "no unit open", "45576153"),
    ("The Lucille", "2", "2", "1139", 2194, "advertised_from", "no unit open", "44275475"),
]


def _assert_deco_rows(rows):
    assert len(rows) == 11
    by = {r["unit_or_floorplan_label"]: r for r in rows}
    assert set(by) == {name for name, *_ in DECO_PLANS}
    highs = []
    for name, beds, baths, sqft, rent, basis, avail, img in DECO_PLANS:
        r = by[name]
        assert r["beds"] == beds and r["baths"] == baths and r["sqft"] == sqft
        assert r["base_rent"] == rent and r["price_basis"] == basis and r["price_status"] == "listed"
        assert avail in r["availability"]
        assert r["layout_image_url"] == f"https://capi.myleasestar.com/v2/dimg/{img}/1000x1000/{img}.jpg"
        highs.append(rent)
        span = re.search(r"\$(\d+)-(\d+)", r["availability"])
        if span:
            highs.append(int(span.group(2)))
    assert min(r["base_rent"] for r in rows) == 1389
    assert max(highs) == 2194


def test_the_deco_chrome_page_when_live_is_akamai_403():
    """The OLL host 403s. The checked-in capture is the source, and the browser is not opened."""
    import subprocess
    from locked_scrape import scrape_property
    rel = "data/ohio_state/chrome_pages/the-deco.html"
    mac = "/Users/elijahwangchen/FML_rebuild/" + rel
    url = "https://oll-leasing.loftliving.com/oll/?siteId=4021219#!/oll/search-floorplan"
    assert (ROOT / rel).is_file()
    assert is_checked_in_chrome_page(rel) and is_checked_in_chrome_page(mac)
    assert not saved_html_banned({"backend": "realpage_oll", "params": {"html_files": [rel]}})
    resolved = LA._abs_params({"page_file": mac, "html_files": [rel]})
    assert resolved["page_file"] == str(ROOT / rel)
    assert resolved["html_files"] == [str(ROOT / rel)]
    calls = []
    real_run = subprocess.run

    def boom(*args, **kwargs):
        calls.append(args)
        raise AssertionError("live browser")

    subprocess.run = boom
    try:
        via_files = LA.HX.EXTRACTORS["realpage_oll"](url, {"html_files": [mac]})
        via_page = LA.HX.EXTRACTORS["realpage_oll"](url, {"page_file": rel})
    finally:
        subprocess.run = real_run
    assert calls == []
    _assert_deco_rows(via_files)
    _assert_deco_rows(via_page)
    cfg = json.loads((ROOT / "data/ohio_state/listing_config.json").read_text())
    pin = next(p for p in cfg["properties"] if p["objectID"] == "the-deco")
    assert pin["backend"] == "realpage_oll" and pin["extractor_type"] == "http"
    assert pin["params"]["html_files"] == [rel]
    assert not saved_html_banned(pin)
    rows, status, ok = scrape_property(pin)
    assert status == "ok" and ok
    _assert_deco_rows(rows)


def test_realpage_oll_without_a_capture_still_opens_the_browser():
    import subprocess
    seen = []
    real_run = subprocess.run

    def fake(cmd, **kwargs):
        seen.append(list(cmd))
        class R:
            stdout = ""
            stderr = ""
        r = R()
        if cmd[0] == "npm":
            r.stdout = "/tmp/node_modules\n"
            return r
        r.stdout = json.dumps([{
            "name": "Live Plan",
            "info": "1 Bed | 1 Bath | 700 sq ft",
            "price": "$1,500*",
            "avail": "(2) Available",
            "img": "https://capi.myleasestar.com/v2/dimg/9/320x320/9.jpg",
        }])
        return r

    subprocess.run = fake
    try:
        rows = LA.HX.EXTRACTORS["realpage_oll"]("https://oll-leasing.example/oll/?siteId=1", {})
        missing = LA.HX.EXTRACTORS["realpage_oll"](
            "https://oll-leasing.example/oll/?siteId=2",
            {"page_file": "data/ohio_state/chrome_pages/missing-deco.html"},
        )
    finally:
        subprocess.run = real_run
    assert any(c[0] == "node" and str(c[1]).endswith("dom_realpage_oll.js") and str(c[2]).endswith("siteId=1") for c in seen)
    assert any(str(c[2]).endswith("siteId=2") for c in seen if c and c[0] == "node")
    assert len(rows) == 1 and len(missing) == 1
    live = rows[0]
    assert live["unit_or_floorplan_label"] == "Live Plan"
    assert live["beds"] == "1" and live["baths"] == "1" and live["sqft"] == "700"
    assert live["base_rent"] == 1500 and live["price_basis"] == "advertised_from" and live["price_status"] == "listed"
    assert live["layout_image_url"] == "https://capi.myleasestar.com/v2/dimg/9/1000x1000/9.jpg"
    assert "2 available" in live["availability"]


OLENTANGY_HTML = """<!DOCTYPE html><body>
<h3 class='title'>Village Studios</h3>
<div class='bedbath'>0 Bedroom | 1 Bathroom</div>
<div class="sqft">313-525 Sq. Ft.</div>
<div class="price">Starting At $879-999</div>
<img data-src="/themes/shared/images/missing.png" alt="Village Studios">
<h3 class='title'>The Bluebird - Classic Village</h3>
<div class='bedbath'>1 Bedroom | 1 Bathroom</div>
<div class="sqft">590 Sq. Ft.</div>
<div class="price">Starting At $989</div>
<img data-src="/uploads/floorplans/images/1023x768G/90306/Village_Classic_1Bed_590B.png" alt="The Bluebird - Classic Village">
</body></html>"""

PELLA_HTML = """<html><body>
<a href="/properties/grandview/855-chambers-rd-apt-17" class="property-teaser "><div class="inner"><strong>1 Bedroom</strong><div>$900.00 /month</div></div><h2><span>855 Chambers Rd Apt 17</span></h2><div class="available-date">Available December 1st, 2026</div></a>
<a href="/index.php/properties/grandview/855-chambers-rd-apt-12" class="property-teaser not-available "><div class="inner"><strong>Efficiency</strong><div>$775.00 - $775.00 /month</div></div><h2><span>855 Chambers Rd Apt 12</span></h2><div class="not-available">Not Available</div></a>
<a href="/properties/grandview/other-building" class="property-teaser "><h2><span>10 Other St</span></h2><strong>1 Bedroom</strong><div>$800.00 /month</div></a>
</body></html>"""

VARSITY_SELECT = """<html><select id="lease_start_window_id">
<option value="22891" selected>Spring Semester (01/09/2027 - 07/31/2027)</option>
<option value="22889">Annual (08/20/2027 - 07/31/2028)</option>
</select></html>"""


def _brochure_pdf():
    stream = """BT
1 0 0 1 40 700 Tm (One Bedroom Layout) Tj
1 0 0 1 40 680 Tm (Price: $940 to $1225) Tj
1 0 0 1 40 660 Tm (600 sq. ft) Tj
1 0 0 1 40 620 Tm (Two Bedroom Breakfast Bar Layout) Tj
1 0 0 1 40 600 Tm (Price: $1085 to $1395) Tj
1 0 0 1 40 580 Tm (800 sq. ft) Tj
1 0 0 1 40 540 Tm (Two Bedroom Open Layout) Tj
1 0 0 1 40 520 Tm (Price: $1085 to $1395) Tj
1 0 0 1 40 500 Tm (800 sq. ft) Tj
ET""".encode()
    body = b"stream\n" + stream + b"\nendstream"
    return b"%PDF-1.4\n" + body + b"\n%%EOF"


def test_olentangy_card_facts_keep_ranges_and_drawings():
    import http_extractors as HX
    saved, HX.fetch = HX.fetch, lambda url, timeout=30: OLENTANGY_HTML
    HX._FETCH_CACHE.clear()
    try:
        rows = LA.text_plan_live("https://www.olentangyvillage.com/olentangy-village-apartments-columbus-oh",
                                 {"card_facts": True})
    finally:
        HX.fetch = saved
        HX._FETCH_CACHE.clear()
    by = {r["unit_or_floorplan_label"]: r for r in rows}
    assert set(by) == {"Village Studios", "The Bluebird - Classic Village"}
    studio = by["Village Studios"]
    assert studio["beds"] == "0" and studio["baths"] == "1" and studio["sqft"] == "313-525"
    assert studio["base_rent"] == 879 and studio["price_basis"] == "advertised_range"
    assert "advertised range $879-$999" in studio["availability"]
    assert studio["layout_image_url"] == ""
    bird = by["The Bluebird - Classic Village"]
    assert bird["beds"] == "1" and bird["sqft"] == "590" and bird["base_rent"] == 989
    assert bird["price_basis"] == "base"
    assert bird["layout_image_url"].endswith("/Village_Classic_1Bed_590B.png")
    conv = LA.convert(studio, {"backend": "text_plan_live", "url": "https://www.olentangyvillage.com/x"},
                      lambda *a: "per_unit", "apartment")
    assert conv["price_min"] == 879 and conv["price_max"] == 999 and conv["sqft"] == "313-525"


def test_pella_keeps_index_php_teasers():
    import http_extractors as HX
    saved = HX.fetch

    def fake(url, timeout=30):
        return PELLA_HTML if "page=0" in url else "<html></html>"

    HX.fetch = fake
    HX._FETCH_CACHE.clear()
    try:
        rows = LA.pella_search("https://pellaco.com/property-search",
                               {"keys": "855 Chambers", "address_match": ["855 chambers"]})
    finally:
        HX.fetch = saved
        HX._FETCH_CACHE.clear()
    by = {r["unit_or_floorplan_label"]: r for r in rows}
    assert set(by) == {"855 Chambers Rd Apt 17", "855 Chambers Rd Apt 12"}
    assert by["855 Chambers Rd Apt 17"]["base_rent"] == 900 and by["855 Chambers Rd Apt 17"]["beds"] == "1"
    assert "December 1st, 2026" in by["855 Chambers Rd Apt 17"]["availability"]
    apt12 = by["855 Chambers Rd Apt 12"]
    assert apt12["beds"] == "0" and apt12["base_rent"] == 775
    assert "not available (leased)" in apt12["availability"]


def test_statehouse_lease_window_selects_annual():
    import http_extractors as HX
    saved, HX.fetch = HX.fetch, lambda url, timeout=30: VARSITY_SELECT
    HX._FETCH_CACHE.clear()
    try:
        url = LA._apply_lease_window(
            "https://entrata.statehousecolumbus.com/columbus/statehouse-varsity/student/",
            {"lease_window": "Annual"})
        again = LA._apply_lease_window(url, {"lease_window": "Annual"})
    finally:
        HX.fetch = saved
        HX._FETCH_CACHE.clear()
    assert url.endswith("?lease_start_window_id=22889")
    assert again == url
    cfg = json.loads((ROOT / "data/ohio_state/listing_config.json").read_text())
    pin = next(p for p in cfg["properties"] if p["objectID"] == "statehouse-varsity")
    assert pin["params"]["lease_window"] == "Annual"
    assert pin["backend"] == "entrata_pp"


def test_colony_text_layer_keeps_three_layouts_without_poppler():
    import shutil
    import listing_adapters_extra as LX
    pdf = _brochure_pdf()
    assert "Breakfast Bar Layout" in LX._pdf_text_layer(pdf)
    real_fetch, real_which = LX._fetch_bytes, shutil.which
    LX._fetch_bytes = lambda url, timeout=60: pdf
    shutil.which = lambda name, *a, **k: None if name in ("pdftotext", "pdftoppm", "tesseract") else real_which(name)
    try:
        rows = LX.text_rows("https://example.test/colony.pdf", {
            "fetch": "pdf_text",
            "price_basis": "advertised_range",
            "note": "brochure PDF page 2",
            "patterns": [{
                "pattern": r"(?P<name>(?:One|Two|Three) Bedroom(?: [A-Z][a-z]+)*?) Layout\W+(?:\w\W+)?Price: \$(?P<price>[\d,]+) to \$(?P<price_hi>[\d,]+)\W+(?:\w\W+)?(?P<sqft>\d{3,4}) sq",
                "label": "{name} (rent range)",
            }],
            "fallback": {"backend": "text_rows", "url": "https://example.test/home", "params": {"patterns": []}},
        })
    finally:
        LX._fetch_bytes = real_fetch
        shutil.which = real_which
    labels = [r["unit_or_floorplan_label"] for r in rows]
    assert labels == ["One Bedroom (rent range)", "Two Bedroom Breakfast Bar (rent range)", "Two Bedroom Open (rent range)"]
    assert [r["base_rent"] for r in rows] == [940, 1085, 1085]
    assert [r["sqft"] for r in rows] == ["600", "800", "800"]
    assert all("advertised range" in r["availability"] for r in rows)


def test_ohio_state_rmr_campus_is_osu():
    cfg = json.loads((ROOT / "campuses/ohio_state.json").read_text())
    assert cfg["rmr_campus"] == "osu"

JONAH_UNIT = {
    "floorplan_title": "Cambridge", "apartment_number": "08-206", "title": "#08-206",
    "bedrooms": "3", "bathrooms": "2", "square_feet": "1306",
    "rent_min": "2037.75", "rent_max": "2037.75",
    "permalink": "/floorplans/unit-abc/",
    "available_display": "Available Now",
    "thumbnail": {"src": "https://elmhurstvillage-apts.com/assets/images/cambridge_single2.svg"},
    "price_entity": {
        "date": "2026-06-01", "termDisplay": "15 months", "pricingReflectFees": True,
        "adjusted": {"low_no_fees": "1994"},
    },
}
JONAH_PLAN = {
    "title": "Sterling", "slug": "sterling", "bedrooms": "1", "bathrooms": "1", "square_feet": "846",
    "rent_min": "1447.75", "availability_count": 7,
    "price_entity": {
        "date": "2026-09-30", "termDisplay": "16 months", "pricingReflectFees": True,
        "adjusted": {"low_no_fees": "1404"},
    },
}


def _jonah_page(payload):
    return '<html><script id="jd-fp-data-script-app" type="application/json">%s</script></html>' % json.dumps(payload)


def test_jonah_app_json_reads_priced_units():
    url = "https://elmhurst.test/floorplans/"
    LA.HX._FETCH_CACHE[url] = _jonah_page({"units": [JONAH_UNIT], "floorplans": [JONAH_PLAN]})
    rows = LA.jonah_app_json(url, {})
    assert len(rows) == 1  # available units, not a second plan-level row
    r = rows[0]
    assert r["unit_or_floorplan_label"] == "Cambridge — #08-206"
    assert r["beds"] == "3" and r["baths"] == "2" and r["sqft"] == "1306"
    assert r["base_rent"] == 1994 and r["total_price_with_mandatory_fees"] == 2037.75
    assert r["price_basis"] == "total" and r["price_status"] == "listed"
    assert r["availability"] == "Available Now — move-in 2026-06-01 — term: 15 months"
    assert r["layout_image_url"].endswith("/cambridge_single2.svg")
    assert r["source_url"] == "https://elmhurst.test/floorplans/unit-abc/"
    conv = LA.convert(r, {"backend": "jonah_app_json", "url": url}, lambda *a: "per_unit", "apartment")
    assert conv["beds"] == 3 and conv["baths"] == 2 and conv["sqft"] == 1306
    assert conv["price_min"] == 1994 and conv["total_price_with_mandatory_fees"] == 2037.75
    assert conv["price_basis"] == "total"
    assert conv["layout_image_url"].endswith("/cambridge_single2.svg")
    missing = "https://elmhurst.test/missing/"
    LA.HX._FETCH_CACHE[missing] = "<html>no script</html>"
    assert LA.jonah_app_json(missing, {}) == []


def test_jonah_app_json_floorplans_when_no_units():
    url = "https://elmhurst.test/floorplans/plans-only/"
    LA.HX._FETCH_CACHE[url] = _jonah_page({"units": [], "floorplans": [JONAH_PLAN]})
    rows = LA.jonah_app_json(url, {})
    assert len(rows) == 1
    r = rows[0]
    assert r["unit_or_floorplan_label"] == "Sterling"
    assert r["beds"] == "1" and r["baths"] == "1" and r["sqft"] == "846"
    assert r["base_rent"] == 1404 and r["total_price_with_mandatory_fees"] == 1447.75
    assert r["price_basis"] == "total"
    assert "7 available" in r["availability"] and "move-in 2026-09-30" in r["availability"]
    assert r["source_url"] == "https://elmhurst.test/floorplans/sterling/"


def test_inventory_models_image_base_and_ucf_pins():
    url = "https://knights.test/models/"
    LA.HX._FETCH_CACHE[url] = (
        '{"$inventory":{"saas_id":"x"},"models":[{"id":"2x2D","label":"2 Bedroom, 2 Bathroom",'
        '"beds":2,"baths":2,"sqft":{"min":1000,"max":1000},"rent":{"min":1516,"max":1516},'
        '"images":[{"uuid":"31815b84-cb04-4bd0-882f-ff7277f3228b"}],"disabled":false,"special":""}]}'
    )
    rows = LA.inventory_models(url, {"image_base": "https://images.myrazz.com/uc-image/"})
    assert len(rows) == 1
    r = rows[0]
    assert r["unit_or_floorplan_label"] == "2x2D (2 Bedroom, 2 Bathroom)"
    assert r["beds"] == "2" and r["baths"] == "2" and r["sqft"] == "1000"
    assert r["base_rent"] == 1516 and r["price_basis"] == "base" and r["price_status"] == "listed"
    assert r["layout_image_url"] == "https://images.myrazz.com/uc-image/31815b84-cb04-4bd0-882f-ff7277f3228b/"
    cfg = json.loads((ROOT / "data/ucf/listing_config.json").read_text())
    elm = next(p for p in cfg["properties"] if p["objectID"] == "elmhurst-village")
    kn = next(p for p in cfg["properties"] if p["objectID"] == "knights-landing-apartments")
    assert elm["backend"] == "jonah_app_json"
    assert elm["url"] == "https://elmhurstvillage-apts.com/floorplans/"
    assert elm["extractor_type"] == "http" and elm["locked"] is True
    assert kn["backend"] == "inventory_models"
    assert kn["url"] == "https://knightslanding.pmiflorida.com/models/"
    assert kn["params"]["image_base"] == "https://images.myrazz.com/uc-image/"
    hunters = next(p for p in cfg["properties"] if p["objectID"] == "hunters-reserve")
    assert hunters.get("backend") != "jonah_app_json"


EASTMARK = """<!DOCTYPE html><html><body>
<div class="fp-card">
  <img src="https://example.com/a1.png">
  <h2 class="fp-title">A1</h2>
  <ul class="fp-details">
    <li class="dynamic-text">
      <span class="dynamic-text-before">1 Bed / 1 Bath</span>
      <span class="dynamic-text-after">533 sq. ft</span>
    </li>
    <li><span class="current-discounted-price">$850</span><span class="lease-term-name">13mo lease</span></li>
  </ul>
  <div class="fp-special-content">$350 off first month</div>
</div>
<div class="fp-card">
  <h2 class="fp-title">B1</h2>
  <div class="fp-col bed-bath">2 Bed, 2 Bath, 900 SqFt</div>
  <div class="fp-options-table">
    <div class="option-row">
      <div class="rent"><span class="fee-transparency-text">$1,200</span></div>
      <div class="lease-term-name">12 Month</div>
    </div>
  </div>
  <span class="current-discounted-price">$9</span>
</div>
<div class="fp-card">
  <h2 class="fp-title">1/office</h2>
  <ul class="fp-details">
    <li><span class="dynamic-text-before">1 Bed / 2 Bath</span><span class="dynamic-text-after">978 sq. ft</span></li>
  </ul>
</div>
</body></html>"""


def test_cherry_street_capture_prices_the_three_plans():
    rel = "data/texas_am/chrome_pages/cherry-street.html"
    page = ROOT / rel
    assert page.is_file() and page.stat().st_size > 100000
    url = "https://cherrystreetapts.com/rates-floorplans/"
    rows = LA._parse_saved_dom("gogetter_wc_floorplans", str(page), url)
    by = {r["unit_or_floorplan_label"]: r for r in rows}
    assert set(by) == {"2 Bedroom, 2 Bath", "1 Bedroom, 1 Bath", "1 Bedroom, 1 Bath Deluxe"}
    assert by["2 Bedroom, 2 Bath"]["beds"] == "2" and by["2 Bedroom, 2 Bath"]["baths"] == "2"
    assert by["2 Bedroom, 2 Bath"]["base_rent"] == 779
    assert by["1 Bedroom, 1 Bath"]["base_rent"] == 1299
    assert by["1 Bedroom, 1 Bath Deluxe"]["base_rent"] == 1379
    assert all(r["price_status"] == "listed" and r["price_basis"] == "base" for r in by.values())
    cfg = json.loads((ROOT / "data/texas_am/listing_config.json").read_text())
    pin = next(p for p in cfg["properties"] if p["objectID"] == "cherry-street")
    assert pin["backend"] == "gogetter_wc_floorplans"
    assert pin["params"]["page_file"] == rel
    assert not saved_html_banned(pin)
    real = LA._siteground_captcha
    LA._siteground_captcha = lambda _url: True
    try:
        from locked_scrape import scrape_property
        got, status, ok = scrape_property(pin)
    finally:
        LA._siteground_captcha = real
    assert status == "ok" and ok
    names = {r["unit_or_floorplan_label"]: r["base_rent"] for r in got}
    assert names == {
        "2 Bedroom, 2 Bath": 779,
        "1 Bedroom, 1 Bath": 1299,
        "1 Bedroom, 1 Bath Deluxe": 1379,
    }


def test_eastmark_card_price_without_option_rows():
    parsed = entrata_rows(EASTMARK)
    assert parsed["variant"] == "A"
    by = {r["unit_or_floorplan_label"]: r for r in parsed["rows"]}
    assert set(by) == {"A1", "B1", "1/office"}
    a1 = by["A1"]
    assert a1["beds"] == "1" and a1["baths"] == "1" and a1["sqft"] == "533"
    assert a1["base_rent"] == 850 and a1["price_basis"] == "base" and a1["price_status"] == "listed"
    assert "13mo lease" in a1["availability"]
    assert a1["layout_image_url"] == "https://example.com/a1.png"
    assert "350" in a1["concessions_raw"]
    # an option-row card still uses that rent, not a stray discounted price
    assert by["B1"]["base_rent"] == 1200 and by["B1"]["beds"] == "2" and by["B1"]["sqft"] == "900"
    office = by["1/office"]
    assert office["beds"] == "1" and office["baths"] == "2" and office["sqft"] == "978"
    assert office["base_rent"] == "" and office["price_status"] == "not_publicly_listed"


def test_saddlewood_rent_pairs_and_plain_lines():
    page = "https://saddlewood.test/floorplans.html"
    LA.HX._FETCH_CACHE[page] = """
      <a href="images/floorplans/4005 1x1.png">One Bedroom / One Bath - 806 Sq.ft*</a>
      <p>Bedrooms</p><p align="right">1</p>
      <p>Bathrooms</p><p align="right">1</p>
      <p>Sq. Ft.*</p><p align="right">806</p>
      <p>Rent</p><p align="right">$899</p>
      <p>Bedrooms</p><p align="right">2</p>
      <p>Bathrooms</p><p align="right">2</p>
      <p>Sq. Ft.*</p><p align="right">1,077</p>
      <p>Rent</p><p align="right">$999</p>
    """
    rows = LA.text_plan_live(page, {})
    assert [(r["unit_or_floorplan_label"], r["sqft"], r["base_rent"]) for r in rows] == [
        ("1 bed / 1 bath", "806", 899),
        ("2 bed / 2 bath", "1077", 999),
    ]
    assert rows[0]["layout_image_url"].endswith("/4005%201x1.png") or rows[0]["layout_image_url"].endswith("/4005 1x1.png")
    assert rows[0]["price_status"] == "listed"
    plain = "https://plain.test/floorplans/"
    LA.HX._FETCH_CACHE[plain] = "<p>A1</p><p>1 bed 1 bath 500 sqft</p><p>$800</p>"
    got = LA.text_plan_live(plain, {})
    assert len(got) == 1 and got[0]["base_rent"] == 800 and got[0]["beds"] == "1"


def test_webflow_fs_classic_and_renovated():
    html = """
    <div role="listitem" class="w-dyn-item"><div class="floorplan_item">
      <img src="https://cdn.example/a1.png" class="floorplan_image"/>
      <h3 class="heading-style-h4">A1</h3>
      <p fs-cmsfilter-field="Room">1 Bedroom</p>
      <p fs-cmsfilter-field="Bath">1</p>
      <p fs-cmsfilter-field="SQFT">612</p>
      <div class="text-block-2">Classic $</div><p fs-cmsfilter-field="Room">1379</p>
      <div class="text-block-2">Renovated $</div><p fs-cmsfilter-field="Room">1479</p>
      <div fs-cmsfilter-field="Available">true</div>
    </div></div>
    <div role="listitem" class="w-dyn-item"><div class="floorplan_item">
      <h3>B4</h3>
      <p fs-cmsfilter-field="Room">4 Beds | 2 Bedroom</p>
      <p fs-cmsfilter-field="Bath">2</p>
      <p fs-cmsfilter-field="SQFT">1084</p>
      <div class="text-block-2">Classic $</div><p fs-cmsfilter-field="Room">499</p>
      <div fs-cmsfilter-field="Available">true</div>
    </div></div>
    """
    rows = LA._webflow_fs_rows(html, "https://www.loftsatwolfpen.com/floor-plans")
    assert [(r["unit_or_floorplan_label"], r["beds"], r["baths"], r["sqft"], r["base_rent"]) for r in rows] == [
        ("A1 (Classic)", "1", "1", "612", 1379),
        ("A1 (Renovated)", "1", "1", "612", 1479),
        ("B4 (Classic)", "2", "2", "1084", 499),
    ]
    assert rows[0]["layout_image_url"].endswith("/a1.png")
    assert "4 Beds" in rows[2]["availability"]
    assert all(r["price_status"] == "listed" for r in rows)


def test_jay_studio_card_has_beds():
    html = """
    <div class="floorplan-listing__card">
      <div class="floorplan-listing__image"><img src="https://example.com/pecos.webp"></div>
      <h3 class="floorplan-listing__name">The Pecos</h3>
      <div class="floorplan-listing__details"><span>Studio | 1 BA</span><span>430 SF</span>
        <span class="floorplan-listing__price">Starting at $1,829</span></div>
    </div>
    <div class="floorplan-listing__card">
      <h3 class="floorplan-listing__name">The San Antonio</h3>
      <div class="floorplan-listing__details"><span>2 BR | 2 BA</span><span>770 SF</span>
        <span>Starting at $1,359</span></div>
    </div>
    """
    rows = {r["unit_or_floorplan_label"]: r for r in LA.lv_fp_rows(html)}
    assert rows["The Pecos"]["beds"] == "0" and rows["The Pecos"]["baths"] == "1"
    assert rows["The Pecos"]["sqft"] == "430" and rows["The Pecos"]["base_rent"] == 1829
    assert rows["The San Antonio"]["beds"] == "2" and rows["The San Antonio"]["base_rent"] == 1359


def test_rise_drops_generic_rate_label():
    api = "https://rise.test/wp-json/gmh-student/floorplans/categories"
    LA.HX._FETCH_CACHE[api] = json.dumps({"Studio": {"floorplans": [{
        "name": "S1", "beds": "1", "baths": "1", "sq_ft_min": "450", "sold_out": False,
        "rates": [{"label": "Starting at", "value": "1820", "special_value": "", "sold_out": False}],
        "thumbnail": {"url": "https://example.com/s1.jpg"},
    }]}})
    bare = LA.wp_entrata_json("https://rise.test/floorplans/", {"api_url": api, "drop_generic_rate_label": True})
    assert bare[0]["unit_or_floorplan_label"] == "S1"
    assert bare[0]["base_rent"] in (1820, "1820") and bare[0]["sqft"] in (450, "450")
    assert bare[0]["layout_image_url"] == "https://example.com/s1.jpg"
    labeled = LA.wp_entrata_json("https://rise.test/floorplans/", {"api_url": api})
    assert labeled[0]["unit_or_floorplan_label"] == "S1 (Starting at)"


def test_jonah_card_starting_price_fills_blank_rent_only():
    blank = dict(JONAH_PLAN, rent_min="", availability_count=0,
                 price_entity={"pricingReflectFees": False})
    card = (
        '<p class="jd-fp-card-info__title">Sterling</p>'
        '<p class="jd-fp-card-info__text"><span>1 bed</span></p>'
        '<p class="jd-fp-card-info__text"><span><b>Starting at $1,209</b></span></p>'
    )
    url = "https://sterling.test/floorplans/"
    LA.HX._FETCH_CACHE[url] = card + _jonah_page({"units": [], "floorplans": [blank]})
    rows = LA.jonah_app_json(url, {})
    assert rows[0]["base_rent"] == 1209 and rows[0]["price_basis"] == "base"
    assert rows[0]["price_status"] == "listed"
    assert "starting at, printed on the floor plan card" in rows[0]["availability"]
    url2 = "https://sterling.test/floorplans/priced/"
    LA.HX._FETCH_CACHE[url2] = card + _jonah_page({"units": [], "floorplans": [JONAH_PLAN]})
    kept = LA.jonah_app_json(url2, {})
    assert kept[0]["base_rent"] == 1404 and kept[0]["total_price_with_mandatory_fees"] == 1447.75
    assert "printed on the floor plan card" not in kept[0]["availability"]


def test_cmd_plan_does_not_shadow_held():
    import argparse
    import importlib.util
    path = ROOT / "tools" / "rmr-building-publisher" / "publish_buildings.py"
    spec = importlib.util.spec_from_file_location("publish_buildings_plan_shadow", path)
    PB = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(PB)
    tmp = Path(tempfile.mkdtemp())
    data = tmp / "data" / "ucf"
    (data / "out").mkdir(parents=True)
    (data / "publish").mkdir(parents=True)
    (data / "out" / "buildings.json").write_text(json.dumps([
        {"objectID": "held-one", "publish_hold": "publish_hold"},
    ]))
    (data / "publish" / "rmr_ids.json").write_text(json.dumps({"held-one": 1, "oak": 2}))
    units = data / "out" / "units_2026-12-18.json"
    units.write_text(json.dumps([{
        "property_objectID": "oak", "name": "A1", "beds": 1, "baths": 1, "sqft": 500,
        "price_min": 1200, "price_max": 1200, "availability": "Available",
        "source_url": "https://example.com/floorplans",
        "layout_image_url": "https://example.com/a1.png",
    }]))
    live = {f"p{i}": {"unit_label": f"Plan {i}", "beds": 2, "baths": 1, "sqft": 800,
                      "base_rent": 1400, "availability": "Available"} for i in range(10)}

    class FakeMCP:
        def call(self, name, args):
            assert name == "get_building"
            return {"building": {"name": "Oak Hall"}, "revision": 1,
                    "profile": {"floorPlans": live, "gallery": [], "image": None}}

    PB.ROOT = tmp
    PB.HERE = tmp / "publisher"
    PB.campus_ids = lambda campus: ("ucf", data)
    PB.mcp = lambda: FakeMCP()
    PB.time.sleep = lambda _s: None
    PB.cmd_plan(argparse.Namespace(campus="ucf", units=str(units), only=None, no_photos=True))
    review = (PB.HERE / "runs" / "ucf" / "2026-12-18" / "review.md").read_text()
    assert "held, not published: held-one (publish_hold)" in review
    assert "HELD: too_many_flips" in review
    assert PB.held(data) == {"held-one": "publish_hold"}


UP_HTML = """<!DOCTYPE html><html><body>
<dialog class="floorplan-modal ground-light" id="fpm-2b-flat" data-plan="2b-flat">
  <h2 class="floorplan-modal__name">2b-Flat</h2>
  <p class="floorplan-modal__spec">2 Bed | 2 Bath</p>
  <p class="floorplan-modal__price"><span class="fprate__label">Starting at</span><strong class="fprate__now">$1,055</strong></p>
  <ul class="fpopts"><li class="fpopts__row"><span class="fpopts__name">Private</span><span class="fpopts__price">$1,055</span></li></ul>
  <img class="floorplan-modal__plan" src="https://www.redcedarflats.com/wp-content/uploads/2026/11/2b-flat.webp">
</dialog>
<dialog class="floorplan-modal ground-light floorplan-modal--sold" id="fpm-1bhc" data-plan="1bhc">
  <h2 class="floorplan-modal__name">1bhc</h2>
  <p class="floorplan-modal__spec">1 Bed | 1 Bath</p>
  <p class="floorplan-modal__price"><span class="fprate__soldout">Sold Out</span></p>
  <img class="floorplan-modal__plan" src="https://www.redcedarflats.com/wp-content/uploads/2026/11/1bhc.jpg">
</dialog>
</body></html>"""

LAKEVIEW_TEXT = (
    "The Studio 1 room/ 1 bathroom (300-400 sq. feet) Starting from $850 "
    "The Geneva 1 bedroom/1 bathroom (700 sq. feet) Starting from $925 "
    "The Chalet 2 bedrooms/1 bathroom (900 sq. feet) Starting from $925 "
    "The Alpine 2 bedrooms/1 bathroom (900 sq. feet) Starting from $925 "
    "The St. Moritz 2 bedrooms/1 bathroom (990 sq. feet) Starting from $1075 "
    "The Aspen 2 bedrooms/1.5 bathrooms (1,100 sq. feet) Starting from $1100"
)
ANDREA_TEXT = (
    "Upcoming Availability.... 2 Bed, Feb 1, 2027, $1000 "
    "Spacious floorpans. One and two bedroom apartments."
)


def test_university_partners_floorplan_modals():
    import listing_adapters_extra as X
    from enrich_listings import basis
    rows = X.university_partners_rows(UP_HTML, "https://www.redcedarflats.com/floor-plans/",
                                      {"note": "per person/per bed"})
    by = {r["unit_or_floorplan_label"]: r for r in rows}
    assert set(by) == {"2b-Flat (Private)", "1bhc"}
    flat = by["2b-Flat (Private)"]
    assert flat["beds"] == "2" and flat["baths"] == "2"
    assert flat["base_rent"] == 1055 and flat["price_basis"] == "base" and flat["price_status"] == "listed"
    assert flat["layout_image_url"].endswith("/2b-flat.webp")
    assert "Starting at" in flat["availability"] and "per person/per bed" in flat["availability"]
    sold = by["1bhc"]
    assert sold["beds"] == "1" and sold["baths"] == "1" and sold["base_rent"] == ""
    assert sold["price_status"] == "not_publicly_listed" and "Sold Out" in sold["availability"]
    cand = {"backend": "university_partners_plans", "url": "https://www.redcedarflats.com/floor-plans/",
            "params": {"basis_bed_match": r"\(Private\)", "note": "per person/per bed"}}
    conv = LA.convert(flat, cand, basis, "apartment")
    assert conv["name"] == "2b-Flat (Private)" and conv["price_min"] == 1055 and conv["rent_basis"] == "per_bed"
    try:
        X.university_partners_rows("<html><body><p>no plans</p></body></html>", "https://x/", {})
    except ValueError as e:
        assert "floorplan-modal" in str(e)
    else:
        raise AssertionError("missing dialogs should fail loudly")


def test_michigan_state_url_and_campus_pins():
    import re
    cfg = json.loads((ROOT / "data/michigan_state/listing_config.json").read_text())
    campus = json.loads((ROOT / "campuses/michigan_state.json").read_text())
    assert campus["rmr_campus"] == "msu"
    by = {p["objectID"]: p for p in cfg["properties"]}
    rc = by["red-cedar-flats"]
    assert rc["backend"] == "university_partners_plans"
    assert rc["url"] == "https://www.redcedarflats.com/floor-plans/"
    assert rc["params"]["basis_bed_match"] == r"\(Private\)"
    assert "wp-json/theme/entrata" not in json.dumps(rc["params"])
    lv = by["lakeview-apartments"]
    assert lv["url"].startswith("https://") and lv["backend"] == "text_rows"
    hits = []
    for pat in lv["params"]["patterns"]:
        hits.extend(re.findall(pat["pattern"], LAKEVIEW_TEXT))
    assert len(hits) == 6
    an = by["andrea-hills-apartments"]
    assert an["url"] == "https://andreahillsapartments.com/"
    priced = [m.groupdict() for m in re.finditer(an["params"]["patterns"][0]["pattern"], ANDREA_TEXT)]
    assert priced == [{"beds": "2", "when": "Feb 1, 2027", "price": "1000"}]
    assert re.search(an["params"]["patterns"][1]["pattern"], ANDREA_TEXT)


def test_howell_pin_reads_jonah_units_as_base_rent():
    url = "https://howell.test/floorplans/"
    unit = {
        "floorplan_title": "S6", "apartment_number": "HOWE10F", "title": "#HOWE10F",
        "bedrooms": "Studio", "bathrooms": "1", "square_feet": "520",
        "rent_min": "3631", "available_display": "Available Now",
        "thumbnail": {"src": "https://thehowellnyc.com/assets/images/s6.svg"},
        "permalink": "/floorplans/unit-x/",
        "price_entity": {"date": "2026-08-25", "pricingReflectFees": False,
                         "adjusted": {"low_no_fees": "3631"}},
    }
    LA.HX._FETCH_CACHE[url] = _jonah_page({"units": [unit], "floorplans": [{"title": "S1"}]})
    rows = LA.jonah_app_json(url, {})
    assert len(rows) == 1
    r = rows[0]
    assert r["unit_or_floorplan_label"] == "S6 — #HOWE10F"
    assert r["beds"] == "0" and r["baths"] == "1" and r["sqft"] == "520"
    assert r["base_rent"] == 3631 and r["total_price_with_mandatory_fees"] == ""
    assert r["price_basis"] == "base" and r["price_status"] == "listed"
    assert r["availability"] == "Available Now — move-in 2026-08-25"
    cfg = json.loads((ROOT / "data/nyu/listing_config.json").read_text())
    pin = next(p for p in cfg["properties"] if p["objectID"] == "the-howell")
    assert pin["backend"] == "jonah_app_json" and pin["params"] == {}
    assert pin["source_id"] == "src_fd19fcfa"
    assert pin["url"] == "https://thehowellnyc.com/floorplans/"


DIME_CSV = """id  ,name ,line,type,floor,currentState ,currentSubState  ,meshId  ,bedrooms,bathrooms,sqft,affordable, leaseStartDate,rent,description,recurringCharges,available,features,images
18H,18H,H,,18,LEASE,Publish,apt_18h,2,2,875,Market,05/30/2025,7800,,70,8/10/26,,
6A,6A,A,,6,LEASE,Publish,apt_6a,2,2,851,Market,05/23/2025,8150,,50,10/6/26,Private Terrace,
OCC,OCC,X,,1,LEASE,Occupied,apt_occ,1,1,100,Market,,9999,,1,1/1/26,,
BLANK,BLANK,X,,1,LEASE,Publish,apt_b,1,1,100,Market,,,,,1/1/26,,
"""


def test_livelease_csv_and_dime_pin():
    import listing_adapters_extra as X
    rows = X.livelease_rows_from_csv(DIME_CSV)
    by = {r["unit_or_floorplan_label"]: r for r in rows}
    assert set(by) == {"Unit 18H", "Unit 6A"}
    h = by["Unit 18H"]
    assert h["beds"] == "2" and h["baths"] == "2" and h["sqft"] == "875"
    assert h["base_rent"] == 7800 and h["price_basis"] == "listed_unit"
    assert h["availability"] == "available 8/10/26"
    assert by["Unit 6A"]["base_rent"] == 8150 and "Private Terrace" in by["Unit 6A"]["availability"]
    page, bundle = "https://livelease.test/", "https://livelease.test/assets/index-TEST.js"
    LA.HX._FETCH_CACHE[page] = '<html><script type="module" src="/assets/index-TEST.js"></script></html>'
    LA.HX._FETCH_CACHE[bundle] = "const SW=`" + DIME_CSV + "`;"
    got = X.livelease_csv(page, {})
    assert [r["unit_or_floorplan_label"] for r in got] == ["Unit 18H", "Unit 6A"]
    cfg = json.loads((ROOT / "data/nyu/listing_config.json").read_text())
    pin = next(p for p in cfg["properties"] if p["objectID"] == "the-dime")
    assert pin["backend"] == "livelease_csv" and pin["source_id"] == "src_820b05af"
    assert pin["url"] == "https://livelease-dime.web.app/"


def test_sightmap_priced_and_ludlow_pin():
    import listing_adapters_extra as X
    orig = LA.HX.sightmap
    try:
        LA.HX.sightmap = lambda url, params: [
            LA.HX._row(unit_or_floorplan_label="APT 10A", base_rent="", price_status="not_publicly_listed"),
            LA.HX._row(unit_or_floorplan_label="APT 10B", base_rent=4500, price_status="listed", price_basis="base"),
        ]
        priced = X.sightmap_priced("https://ludlow.test/", {"api_url": "x"})
        assert [r["unit_or_floorplan_label"] for r in priced] == ["APT 10B"]
        LA.HX.sightmap = lambda url, params: [
            LA.HX._row(unit_or_floorplan_label="APT 10A", base_rent="", price_status="not_publicly_listed"),
        ]
        empty = X.sightmap_priced("https://ludlow.test/", {"api_url": "x", "empty_label": "none today"})
        assert len(empty) == 1 and empty[0]["unit_or_floorplan_label"].startswith("(")
        assert empty[0]["availability"] == "none today" and empty[0]["price_status"] == "not_publicly_listed"
    finally:
        LA.HX.sightmap = orig
    cfg = json.loads((ROOT / "data/nyu/listing_config.json").read_text())
    pin = next(p for p in cfg["properties"] if p["objectID"] == "the-ludlow")
    assert pin["backend"] == "sightmap_priced" and pin["source_id"] == "src_7ee7df97"
    assert pin["url"] == "https://www.bozzuto.com/apartments-for-rent/ny/new-york/the-ludlow/floor-plans"
    assert pin["params"]["api_url"] == "https://sightmap.com/app/api/v1/jlw0nrjrp2y/sightmaps/121179"


def test_icon_222_link_between_address_and_bed():
    import re
    import listing_adapters_extra as X
    cfg = json.loads((ROOT / "data/nyu/listing_config.json").read_text())
    pin = next(p for p in cfg["properties"] if p["objectID"] == "222-east-12th-street")
    assert pin["source_id"] == "src_baf1a48f"
    old = "222 East 12th Street East Village Studio $5,200/mo"
    assert re.search(pin["params"]["patterns"][0]["pattern"], old).group("price") == "5,200"
    hit = "https://icon.test/222-hit"
    LA.HX._FETCH_CACHE[hit] = (
        "<html><body>"
        "<a href=\"https://iconrealtymgmt.com/listing/x\">222 East 12th Street</a>"
        "<div>East Village</div><div>Studio convertible One Bedroom</div><div>$4,250/mo.</div>"
        "<a href=\"https://iconrealtymgmt.com/listing/y\">222 East 12th Street</a>"
        "<div>East Village</div><div>One Bedroom</div><div>$4,100/mo.</div>"
        "</body></html>"
    )
    rows = X.text_rows(hit, pin["params"])
    by = {r["unit_or_floorplan_label"]: r for r in rows}
    assert set(by) == {"Studio convertible One Bedroom", "One Bedroom"}
    assert by["Studio convertible One Bedroom"]["base_rent"] == 4250 and by["Studio convertible One Bedroom"]["beds"] == "0"
    assert by["One Bedroom"]["base_rent"] == 4100 and by["One Bedroom"]["beds"] == "1"
    miss = "https://icon.test/222-miss"
    LA.HX._FETCH_CACHE[miss] = (
        "<html><body><p>1 - 36 of 36 listings</p>"
        "<a href=\"https://iconrealtymgmt.com/listing/z\">441 East 9th Street</a>"
        "<div>East Village</div><div>One Bedroom</div><div>$4,500/mo.</div></body></html>"
    )
    gone = X.text_rows(miss, pin["params"])
    assert len(gone) == 1 and gone[0]["unit_or_floorplan_label"] == "(no active listings)"
    assert gone[0]["price_status"] == "not_publicly_listed"


# objectID -> (priced rows, low, high, rows whose name is per person)
DTN_SECURECAFE = {
    "abbott-pointe": (3, 402, 1209, 2),
    "arbor-glen-apartments": (8, 486, 1575, 5),
    "campus-hill-apartments": (1, 513, 513, 1),
    "capitol-villa-apartments": (7, 421, 1173, 6),
    "carriage-hill-east": (4, 1050, 1680, 0),
    "cedar-village-apartments": (3, 983, 1199, 2),
    "glenwood": (5, 430, 845, 5),
    "the-oaks-apartments": (6, 485, 1335, 4),
    "collingwood-apartments": (2, 450, 575, 2),
}


def test_dtn_securecafe_chrome_pages():
    """SightMap show_pricing is false. The SecureCafe capture is the priced page.
    rentcafe_inline does not match this theme. text_rows reads the checked-in HTML.
    A name that says per person is per bed; the other plans on the same page stay per unit."""
    import re
    import listing_adapters_extra as X
    from enrich_listings import basis
    cfg = json.loads((ROOT / "data/michigan_state/listing_config.json").read_text())
    by = {p["objectID"]: p for p in cfg["properties"]}
    assert sum(n for n, *_ in DTN_SECURECAFE.values()) == 39
    for slug, (n, lo, hi, per_n) in DTN_SECURECAFE.items():
        pin = by[slug]
        rel = f"data/michigan_state/chrome_pages/{slug}.html"
        assert pin["backend"] == "text_rows" and pin["extractor_type"] == "http"
        assert pin["url"].startswith("https://") and "securecafe.com/onlineleasing/" in pin["url"]
        assert pin["url"].endswith("/floorplans.aspx")
        assert pin["params"]["html_files"] == [rel]
        assert pin["params"]["basis_bed_match"] == "per person"
        assert "per person" not in pin["params"]["note"] and "per bed" not in pin["params"]["note"]
        assert (ROOT / rel).is_file()
        assert not saved_html_banned(pin)
        rows = X.text_rows(pin["url"], LA._abs_params(pin["params"]))
        priced = [r for r in rows if r.get("base_rent") not in ("", None)]
        rents = [r["base_rent"] for r in priced]
        assert len(priced) == n, (slug, len(priced), [r["unit_or_floorplan_label"] for r in priced])
        assert min(rents) == lo and max(rents) == hi
        per = whole = 0
        for r in priced:
            conv = LA.convert(r, {"backend": pin["backend"], "url": pin["url"], "params": pin["params"]},
                              basis, pin["building_type"])
            assert conv["price_min"] == r["base_rent"]
            if conv["rent_basis"] == "per_bed":
                per += 1
                assert re.search(r"per person", conv["name"], re.I)
            else:
                assert conv["rent_basis"] == "per_unit"
                whole += 1
                assert not re.search(r"per person", conv["name"], re.I)
        assert per == per_n and whole == n - per_n, (slug, per, whole)
    oaks = by["the-oaks-apartments"]
    oak_rows = X.text_rows(oaks["url"], LA._abs_params(oaks["params"]))
    split = next(r for r in oak_rows if r["unit_or_floorplan_label"].startswith("2 Bedroom Split Level for 2"))
    assert split["sqft"] == "837.5" and split["baths"] == "1.5" and split["base_rent"] == 758


ALIGHT_CARD = """<div id="floorplan-1" class="floorplan margin-pad">
  <div class="big-label">4B</div>
  <h2><span class="nobreak">4 Bedroom</span>, 4 Bath*</h2>
  <h4 class="rate"><del class="rate-strikethrough"><sup>$</sup>705<span class="not-bold">*</span></del>
    <span class="special-rates"><sup>$</sup>605<span class="not-bold">*</span></span></h4>
  <span class="tier-contracts"> LIMITED SPACES</span>
  <img src="https://alight-tempe.com/plan-4.jpg">
</div>
<div id="floorplan-1" class="floorplan margin-pad">
  <div class="big-label">4B</div>
  <h2><span class="nobreak">4 Bedroom</span>, 4 Bath*</h2>
  <h4 class="rate"><del class="rate-strikethrough"><sup>$</sup>705</del> <span class="special-rates"><sup>$</sup>605</span></h4>
</div>"""

LARK_CARD = """<div id="floorplan-9" class="floorplan">
  <h2>2 Bedroom<br>2 Bath*</h2>
  <h4 class="rate"><del class="rate-strikethrough">$979</del> <span class="special-rates">$879</span></h4>
  <span class="tier-contracts">LIMITED</span>
</div>"""

AIRO_JS = (
    'plans:[{id:"plan-1b1b",name:"1-Bedroom, 1-Bath",badge:"All-Inclusive",'
    'tagline:"Spacious 1-Bedroom, 1-Bath | All-Inclusive Utilities Included",price:"$1,455",'
    'lease:"12-Month Lease",priceNote:"x",floorPlanImage:"/airo-assets/images/pages/floor-plans/1bed-1bath",'
    'included:[{id:"inc1",item:"Water"}]},{id:"plan-2b2b",name:"2-Bedroom, 2-Bath",badge:"All-Inclusive",'
    'tagline:"Spacious 2-Bedroom, 2-Bath | All-Inclusive Utilities Included",price:"$1,855",'
    'lease:"12-Month Lease",priceNote:"x",floorPlanImage:"/airo-assets/images/pages/floor-plans/2bed-2bath"}]'
)


def test_ion_wp_rates_half_bath_and_cleared_siteground_referrer():
    """A cleared SiteGround check leaves sgcaptcha in a pixel referrer. The cards are still the rates page.
    4½ Bath is 4.5, not a missing bath count."""
    html = """<img src="https://bat.bing.com/action/0?r=https%3A%2F%2Flarkwestlafayette.com%2F.well-known%2Fsgcaptcha%2F">
<div id="floorplan-2" class="floorplan">
  <h2>4 Bedroom<br>4½ Bath*</h2>
  <h4 class="rate"><sup>$</sup>595<span class="not-bold">*</span></h4>
  <span class="tier-contracts"> LIMITED SPACES</span>
</div>"""
    path = Path(tempfile.mkdtemp()) / "lark.html"
    path.write_text(html)
    assert LA._bot_challenge(html)
    rows = LA.ion_wp_rates("https://larkwestlafayette.com/rates-floorplans/", {"html_files": [str(path)]})
    assert len(rows) == 1
    assert rows[0]["unit_or_floorplan_label"] == "4 Bedroom 4½ Bath"
    assert rows[0]["beds"] == "4" and rows[0]["baths"] == "4.5" and rows[0]["base_rent"] == 595
    assert rows[0]["price_status"] == "listed"
    stacked = """<div id="floorplan-2" class="floorplan">
  <h2>3 BEDROOM<br>3½ BATH*</h2>
  <h4 class="rate double-line"><del class="rate-strikethrough"><sup>$</sup>779</del>
    <span class="special-rates"><sup>$</sup>679<span class="not-bold"></span></span></h4>
  <span class="tier-contracts"> LIMITED SPACES</span>
</div>
<h4 class="rate-select-title">Rates and availability</h4>"""
    stacked_rows = LA._ion_wp_rate_rows(stacked, {})
    assert len(stacked_rows) == 1
    assert stacked_rows[0]["baths"] == "3.5" and stacked_rows[0]["base_rent"] == 679
    assert "was $779" in stacked_rows[0]["concessions_raw"]


def test_ion_wp_rates_special_beats_struck_price():
    rows = LA._ion_wp_rate_rows(ALIGHT_CARD + LARK_CARD, {"name_from": "big_label"})
    by = {r["unit_or_floorplan_label"]: r for r in rows}
    assert set(by) == {"4B", "2 Bedroom 2 Bath"}
    four = by["4B"]
    assert four["beds"] == "4" and four["baths"] == "4" and four["base_rent"] == 605
    assert four["price_basis"] == "base" and "was $705" in four["concessions_raw"]
    assert four["layout_image_url"].endswith("/plan-4.jpg")
    assert "LIMITED SPACES" in four["availability"] and "per bed" in four["availability"]
    two = by["2 Bedroom 2 Bath"]
    assert two["beds"] == "2" and two["base_rent"] == 879 and "was $979" in two["concessions_raw"]
    assert LA._bot_challenge("<html><title>Robot Challenge Screen</title>complete the captcha</html>")
    assert LA.ion_wp_rates("https://uhtempe.com/rates-floorplans", {"html_files": [_write_challenge()]}) == []


def _write_challenge():
    p = Path(tempfile.mkdtemp()) / "challenge.html"
    p.write_text("<html><title>Robot Challenge Screen</title>Please complete the captcha below</html>")
    return str(p)


def test_airo_bundle_plans():
    rows = LA._airo_plans_from_js(AIRO_JS, "https://www.apacherock.com/floor-plans")
    assert [(r["unit_or_floorplan_label"], r["beds"], r["baths"], r["base_rent"]) for r in rows] == [
        ("Spacious 1-Bedroom, 1-Bath", "1", "1", 1455),
        ("Spacious 2-Bedroom, 2-Bath", "2", "2", 1855),
    ]
    assert rows[0]["layout_image_url"] == "https://www.apacherock.com/airo-assets/images/pages/floor-plans/1bed-1bath"
    assert "12-Month Lease" in rows[0]["availability"] and "all-inclusive" in rows[0]["availability"]
    assert LA._airo_bundle_rows("https://example.test/", "<html><title>Ordinary</title></html>") is None


CAMPUS_EDGE_TEXT = (
    "(img: 4 Bed - 4.5 Bath Townhome floorplan image) 4 Bed - 4.5 Bath Townhome $1,339-$1,359 Per Installment/Person "
    "(img: 3 Bed - 2 Bath floorplan image) 3 Bed - 2 Bath $1,414 Per Installment/Person "
    "(img: Studio F floorplan image) Studio F $1,394-$1,494 Per Installment/Person "
    "(img: Efficiency A floorplan image) Efficiency A $1,594-$1,644 Per Installment/Person"
)


def test_purdue_batch_pins():
    import re
    cfg = json.loads((ROOT / "data/purdue/listing_config.json").read_text())
    by = {p["objectID"]: p for p in cfg["properties"]}
    lark = by["lark-west-lafayette"]
    assert lark["backend"] == "ion_wp_rates" and lark["params"]["render"] is True
    assert lark["url"] == "https://larkwestlafayette.com/rates-floorplans/"
    red = by["redpoint-west-lafayette"]
    assert red["backend"] == "ion_wp_rates" and red["params"]["render"] is True
    assert red["url"] == "https://redpoint-westlafayette.com/rates-floorplans/"
    https_pins = {
        "river-walk-apartments": "https://www.riverwalkapartmenthomes.com/floorplans/",
        "beau-jardin-apartments": "https://www.beaujardinapartments.com/floorplans/",
        "nobb-hill-apartments": "https://www.nobbhillapartments.com/floorplans/",
        "peppermill-village-apartments": "https://www.peppermillvillageapartments.com/floorplans/",
        "south-street-lofts": "https://www.southstreetlofts.com/floorplans/",
    }
    for oid, url in https_pins.items():
        assert by[oid]["url"] == url and by[oid]["backend"] == "text_rows"
    edge = by["campus-edge-on-pierce"]
    found = []
    for pat in edge["params"]["patterns"]:
        for m in re.finditer(pat["pattern"], CAMPUS_EDGE_TEXT):
            found.append((m.group("name"), m.group("price"), m.groupdict().get("price_hi"), m.groupdict().get("baths") or pat.get("beds")))
    assert found == [
        ("4 Bed - 4.5 Bath Townhome", "1,339", "1,359", "4.5"),
        ("3 Bed - 2 Bath", "1,414", None, "2"),
        ("Studio F", "1,394", "1,494", "0"),
        ("Efficiency A", "1,594", "1,644", "0"),
    ]
    assert "Empty heading" not in json.dumps(edge["params"])
    aviada = by["aviada"]
    assert aviada["backend"] == "text_rows"
    assert aviada["url"] == "https://www.aviadaapts.com/floor-plans/"
    assert aviada["params"]["html_files"] == ["data/purdue/chrome_pages/aviada.html"]


# name -> beds, baths, sqft, starting rent. Studios are beds 0.
AVIADA_PLANS = {
    "Cockpit": ("0", "1", "499", 1309),
    "Elevation": ("0", "1", "499", 1349),
    "Cargo": ("0", "1", "499", 1599),
    "Airframe": ("0", "1", "499", 1649),
    "Engine": ("1", "1", "677", 1615),
    "Flightpath": ("1", "1", "677", 1650),
    "Jetstream": ("1", "1", "723", 1750),
    "Rudder": ("1", "1", "815", 1800),
    "Propeller": ("1", "1", "815", 1819),
    "Stabilizer": ("2", "2", "1027", 2000),
    "Tailwind": ("2", "2", "1063", 2050),
    "Turbine": ("2", "2", "1137", 2150),
}


def _assert_aviada_rows(rows):
    priced = [r for r in rows if r.get("base_rent") not in ("", None)]
    by = {r["unit_or_floorplan_label"]: r for r in priced}
    assert set(by) == set(AVIADA_PLANS)
    assert len(priced) == 12
    rents = []
    for name, (beds, baths, sqft, price) in AVIADA_PLANS.items():
        r = by[name]
        assert r["beds"] == beds and r["baths"] == baths and r["sqft"] == sqft
        assert r["base_rent"] == price and r["price_basis"] == "advertised_from"
        assert r["price_status"] == "listed"
        rents.append(price)
    assert min(rents) == 1309 and max(rents) == 2150


def test_aviada_chrome_page():
    """Box Chrome saved the RentPress floor plans with no checkbox. text_rows reads that file
    and does not open the live URL (429, then Confirm you are human)."""
    import listing_adapters_extra as X
    from locked_scrape import scrape_property
    rel = "data/purdue/chrome_pages/aviada.html"
    mac = "/Users/elijahwangchen/FML_rebuild/" + rel
    page = (ROOT / rel).read_text(errors="replace")
    assert "Confirm you are human" not in page and "I am human" not in page
    assert is_checked_in_chrome_page(rel) and is_checked_in_chrome_page(mac)
    cfg = json.loads((ROOT / "data/purdue/listing_config.json").read_text())
    pin = next(p for p in cfg["properties"] if p["objectID"] == "aviada")
    assert pin["backend"] == "text_rows" and pin["extractor_type"] == "http"
    assert pin["params"]["html_files"] == [rel]
    assert "fetch" not in pin["params"]
    assert not saved_html_banned(pin)
    assert resolve_repo_file(mac) == str(ROOT / rel)
    called = []
    real_fetch, real_rendered = X.HX.fetch, X._rendered

    def _boom(*a, **k):
        called.append(a[:1])
        raise AssertionError("live fetch")

    X.HX.fetch = _boom
    X._rendered = _boom
    try:
        rows = X.text_rows(pin["url"], LA._abs_params({"html_files": [mac], **{k: v for k, v in pin["params"].items() if k != "html_files"}}))
        scraped, status, ok = scrape_property(pin)
        assert called == []
        missing = X.text_rows(pin["url"], {
            "html_files": ["data/purdue/chrome_pages/aviada-missing.html"],
            "fetch": "render",
            "patterns": pin["params"]["patterns"],
            "price_basis": "advertised_from",
        })
    finally:
        X.HX.fetch, X._rendered = real_fetch, real_rendered
    assert called == [] and missing == []
    _assert_aviada_rows(rows)
    assert status == "ok" and ok is True
    _assert_aviada_rows(scraped)


def test_arizona_state_campus_and_fixed_pins():
    sys.path.insert(0, str(ROOT / "tools" / "rmr-building-publisher"))
    from publish_buildings import campus_ids
    assert campus_ids("arizona_state")[0] == "asu"
    cfg = json.loads((ROOT / "data/arizona_state/listing_config.json").read_text())
    by = {p["objectID"]: p for p in cfg["properties"]}
    assert by["west-6th"]["url"] == "https://www.west6th.com/floor-plans/"
    assert by["the-howe-apartments"]["url"] == "https://thehoweapartments.com/floorplans"
    assert by["hayden-lane-apartments"]["url"] == "https://www.haydenlaneapts.com/floorplans/"
    assert by["red-sea-grove-apartments"]["url"] == "https://redseagrove.com/availability/"
    assert by["apache-rock-apartments"]["url"] == "https://www.apacherock.com/floor-plans"
    assert by["apache-rock-apartments"]["backend"] == "hyphen_plan_lines"
    for slug in ("volta-on-broadway", "the-retreat-at-rio-salado", "riverside"):
        assert by[slug]["backend"] == "g5_graphql_floorplans"
        assert by[slug]["params"]["location_urn"].startswith("g5-cl-")
        assert "api_url" not in by[slug]["params"]
    alight = by["alight-tempe"]
    assert alight["backend"] == "ion_wp_rates" and alight["params"]["render"] is True
    assert alight["params"]["name_from"] == "big_label"
    uh = by["university-house-tempe"]
    rel = "data/arizona_state/chrome_pages/university-house-tempe.html"
    assert uh["backend"] == "ion_wp_rates" and uh["extractor_type"] == "http"
    assert uh["url"] == "https://uhtempe.com/rates-floorplans"
    assert uh["params"]["html_files"] == [rel]
    assert (ROOT / rel).is_file()
    assert not saved_html_banned(uh)
    rows = LA.ion_wp_rates(uh["url"], LA._abs_params(uh["params"]))
    rents = [r["base_rent"] for r in rows if r.get("base_rent") not in ("", None)]
    assert len(rows) == 17 and len(rents) == 17
    assert min(rents) == 675 and max(rents) == 1525
    assert rows[0]["unit_or_floorplan_label"] == "5 Bedroom 3 Bath (Standard)"
    assert rows[-1]["unit_or_floorplan_label"] == "1 Bedroom 1 Bath"
    assert "was $1625" in rows[-1]["concessions_raw"]
    sun = by["suncadia-apartments"]
    assert sun["backend"] == "jsonld_floorplan_offers"
    assert sun["url"] == "https://www.harborgroupmanagement.com/apartments/az/tempe/505-west/floor-plans"
    assert sun["extractor_type"] == "http"
    assert by["venture-on-wilson"]["backend"] == "appfolio_smart"


def test_suncadia_floorplan_offers_match_the_cards():
    """505 West prints Starting at on schema.org FloorPlan.offers, not on Knock units."""
    html = """
    <script type="application/ld+json">{
      "@graph": [
        {"@type": "FloorPlan", "name": "Havasu Renovated", "numberOfBedrooms": 2,
         "numberOfBathroomsTotal": 2, "floorSize": {"value": 1006},
         "numberOfAvailableAccommodationUnits": {"value": 8},
         "image": "https://cdngeneralcf.rentcafe.com/havasu.jpg",
         "offers": {"@type": "Offer", "price": 1200, "priceCurrency": "USD"}},
        {"@type": "FloorPlan", "name": "Rillito", "numberOfBedrooms": 1,
         "numberOfBathroomsTotal": 1, "floorSize": {"value": 720},
         "numberOfAvailableAccommodationUnits": {"value": 8},
         "offers": {"price": 990}},
        {"@type": "FloorPlan", "name": "Rillito Renovated", "numberOfBedrooms": 1,
         "numberOfBathroomsTotal": 1, "floorSize": {"value": 720},
         "numberOfAvailableAccommodationUnits": {"value": 8},
         "offers": {"price": 1040}},
        {"@type": "FloorPlan", "name": "Colorado", "numberOfBedrooms": 3,
         "numberOfBathroomsTotal": 2, "floorSize": {"value": 1194}}
      ]
    }</script>
    """
    real = LA.HX.fetch
    LA.HX.fetch = lambda url, timeout=30: html
    try:
        rows = LA.HX.EXTRACTORS["jsonld_floorplan_offers"](
            "https://www.harborgroupmanagement.com/apartments/az/tempe/505-west/floor-plans", {})
    finally:
        LA.HX.fetch = real
    by = {r["unit_or_floorplan_label"]: r for r in rows}
    assert set(by) == {"Havasu Renovated", "Rillito", "Rillito Renovated", "Colorado"}
    assert by["Havasu Renovated"]["base_rent"] == 1200
    assert by["Havasu Renovated"]["beds"] == "2" and by["Havasu Renovated"]["baths"] == "2"
    assert by["Havasu Renovated"]["sqft"] == "1006"
    assert by["Havasu Renovated"]["availability"] == "starting at; 8 available"
    assert by["Havasu Renovated"]["layout_image_url"].endswith("havasu.jpg")
    assert by["Rillito"]["base_rent"] == 990 and by["Rillito"]["sqft"] == "720"
    assert by["Rillito Renovated"]["base_rent"] == 1040
    assert by["Colorado"]["base_rent"] == "" and by["Colorado"]["price_status"] == "not_publicly_listed"


# objectID -> (priced rows, low, high). Shown card rent, not a struck previous rent.
NYU_EQUITY = {
    "71-broadway": (8, 4393, 7235),
    "parc-east": (12, 4706, 7443),
    "600-washington": (2, 5487, 5978),
    "777-6th-avenue": (11, 4553, 8857),
    "beatrice": (10, 4880, 7497),
    "prism-at-park-avenue-south": (13, 4790, 7810),
    "the-brooklyner": (22, 3165, 5556),
    "180-montague": (4, 4675, 4948),
    "atelier": (3, 5430, 5483),
    "the-pier": (11, 3630, 5513),
    "70-greene": (19, 3150, 6145),
}

# Room-bar row only. Neighborhood cards on the same capture are not this building's rows.
NYU_HERITAGE = {
    "heritage-133-west-3rd": ("Four Bedroom", "4", "340", 12000),
    "heritage-35-east-7th": ("Two Bedroom", "2", "295", 6600),
    "heritage-111-east-39th": ("Two Bedroom", "2", "380", 5400),
}

EQUITY_CARD = """
<ea5-unit>
  <p class="pricing-container">
    <span ng-show="false" class="strikethrough-pricing ng-binding ng-hide">$4,981</span>
    <span ng-show="true" class="pricing ng-binding">$4,856</span>
    <span ng-show="false" class="pricing ng-binding ng-hide">$4,856</span>
  </p>
  <p class="pricing-container ng-hide">
    <span ng-show="false" class="strikethrough-pricing ng-binding ng-hide">$0</span>
    <span ng-show="true" class="pricing ng-binding"></span>
  </p>
  <div class="col-4 specs">
    <p>1 Bed <b>/</b> 1 Bath</p>
    <p><span>764 sq. ft.</span> <b>/</b> Floor 7</p>
    <p>Available 12/18/2026</p>
  </div>
  <div class="col-5 floorplan">
    <img class="floorplan-img lazyload" data-src="https://media.equityapartments.com/plan.gif" alt="B">
  </div>
  <a href="https://example.test/apply?unit_number=7B">Apply</a>
</ea5-unit>
<ea5-unit>
  <p class="pricing-container">
    <span ng-show="true" class="pricing ng-binding">$5,441</span>
  </p>
  <div class="col-4 specs">
    <p>1 Bed / 1 Bath</p>
    <p>590 sq. ft. / Penthouse</p>
    <p>Available 1/20/2027</p>
  </div>
  <div class="col-5 floorplan">
    <img class="floorplan-img" data-src="https://media.equityapartments.com/ph.gif" alt="1 Bedroom E">
  </div>
  <a href="https://example.test/apply?unit_number=E507">Apply</a>
</ea5-unit>
"""


def test_nyu_equity_and_heritage_chrome_pages():
    """Cloudflare 403 and SiteGround 202 are not fetched. The checked-in capture is the page."""
    import listing_adapters_extra as X
    from enrich_listings import basis
    from locked_scrape import scrape_property
    cfg = json.loads((ROOT / "data/nyu/listing_config.json").read_text())
    by = {p["objectID"]: p for p in cfg["properties"]}
    assert sum(n for n, *_ in NYU_EQUITY.values()) == 115
    real_fetch = LA.HX.fetch
    def _no_fetch(*a, **k):
        raise AssertionError("live fetch")
    LA.HX.fetch = _no_fetch
    page = Path(tempfile.mkdtemp()) / "card.html"
    page.write_text("<html><title>Parc East</title>" + EQUITY_CARD + "</html>")
    # A path outside chrome_pages is banned for a production pin. The parser itself can read a temp file
    # when the caller passes it; the pin test below uses the checked-in path.
    try:
        rows = X.equity_units("https://www.equityapartments.com/example", {"html_files": [str(page)]})
        assert [(r["unit_or_floorplan_label"], r["beds"], r["sqft"], r["base_rent"]) for r in rows] == [
            ("B - Floor 7 - 7B", "1", "764", 4856),
            ("1 Bedroom E - Penthouse - E507", "1", "590", 5441),
        ]
        assert rows[0]["concessions_raw"].startswith("was $4981")
        assert rows[1]["concessions_raw"] == ""
        assert "equityapartments.com/plan.gif" in rows[0]["layout_image_url"]
        try:
            X.equity_units("https://www.equityapartments.com/example", {"html_files": []})
        except AssertionError:
            pass
        else:
            raise AssertionError("empty html_files should have fetched")
        mac = "/Users/elijahwangchen/FML_rebuild/data/nyu/chrome_pages/71-broadway.html"
        mac_rows = X.equity_units("https://www.equityapartments.com/new-york-city/financial-district/71-broadway-apartments",
                                  {"html_files": [mac]})
        assert len(mac_rows) == 8 and mac_rows[0]["base_rent"] == 4393
        for slug, (n, lo, hi) in NYU_EQUITY.items():
            pin = by[slug]
            rel = f"data/nyu/chrome_pages/{slug}.html"
            assert pin["backend"] == "equity_units" and pin["extractor_type"] == "http"
            assert pin["params"]["html_files"] == [rel]
            assert (ROOT / rel).is_file()
            assert not saved_html_banned(pin)
            rows, status, ok = scrape_property(pin)
            assert status == "ok" and ok, (slug, status)
            priced = [r for r in rows if r.get("base_rent") not in ("", None)]
            rents = [r["base_rent"] for r in priced]
            assert len(priced) == n and len(rows) == n, (slug, len(priced))
            assert min(rents) == lo and max(rents) == hi
            for r in priced:
                assert r["beds"] not in ("", None) and r["baths"] not in ("", None) and r["sqft"]
                assert "equityapartments.com" in (r.get("layout_image_url") or "")
                assert r["price_basis"] == "listed_unit"
                conv = LA.convert(r, {"backend": pin["backend"], "url": pin["url"], "params": pin["params"]},
                                  basis, pin["building_type"])
                assert conv["price_min"] == r["base_rent"]
                assert conv["rent_basis"] == "per_unit"
        parc = X.equity_units(by["parc-east"]["url"], LA._abs_params(by["parc-east"]["params"]))
        unit = next(r for r in parc if r["unit_or_floorplan_label"].endswith("7B"))
        assert unit["base_rent"] == 4856 and "was $4981" in unit["concessions_raw"]
        atelier = X.equity_units(by["atelier"]["url"], LA._abs_params(by["atelier"]["params"]))
        ph = next(r for r in atelier if r["unit_or_floorplan_label"].endswith("E507"))
        assert ph["unit_or_floorplan_label"] == "1 Bedroom E - Penthouse - E507"
        assert ph["base_rent"] == 5441 and ph["sqft"] == "590"
        brook = X.equity_units(by["the-brooklyner"]["url"], LA._abs_params(by["the-brooklyner"]["params"]))
        bare = next(r for r in brook if r["unit_or_floorplan_label"].endswith("07H"))
        assert "Floor" not in bare["unit_or_floorplan_label"] and bare["beds"] == "2" and bare["sqft"] == "976"
        pier = X.equity_units(by["the-pier"]["url"], LA._abs_params(by["the-pier"]["params"]))
        nofl = next(r for r in pier if r["unit_or_floorplan_label"].endswith("1-246"))
        assert nofl["base_rent"] == 3825 and "Floor" not in nofl["unit_or_floorplan_label"]
        greene = X.equity_units(by["70-greene"]["url"], LA._abs_params(by["70-greene"]["params"]))
        assert any(r["beds"] == "3" and r["base_rent"] for r in greene)
        for slug, (name, beds, sqft, price) in NYU_HERITAGE.items():
            pin = by[slug]
            rel = f"data/nyu/chrome_pages/{slug}.html"
            assert pin["backend"] == "text_rows" and pin["extractor_type"] == "http"
            assert pin["params"]["html_files"] == [rel]
            assert pin["params"]["section"] == ["Share", "Other apartments"]
            assert (ROOT / rel).is_file()
            assert not saved_html_banned(pin)
            rows, status, ok = scrape_property(pin)
            assert status == "ok" and ok, (slug, status)
            priced = [r for r in rows if r.get("base_rent") not in ("", None)]
            assert len(priced) == 1, (slug, [r["unit_or_floorplan_label"] for r in rows])
            row = priced[0]
            assert row["unit_or_floorplan_label"] == name
            assert row["beds"] == beds and row["sqft"] == sqft and row["base_rent"] == price
            assert row["price_basis"] == "advertised_from"
            conv = LA.convert(row, {"backend": pin["backend"], "url": pin["url"], "params": pin["params"]},
                              basis, pin["building_type"])
            assert conv["price_min"] == price and conv["beds"] == int(beds) and conv["sqft"] == int(sqft)
            assert conv["rent_basis"] == "per_unit"
            assert "advertised from" in (conv["availability"] or "")
    finally:
        LA.HX.fetch = real_fetch


HENDRICKS_AND_TROUT = """<html><body>
<!-- <tr><td>1210 N Atherton St #108</td><td>$775.00</td><td>4</td><td>2</td><td>1</td></tr> -->
<table><tr><td>309 W Beaver Ave #1 (June)</td><td>$2,000.00</td><td>4</td><td>2</td><td>1</td></tr></table>
<!-- <!-- <div>The Porch 234 - 240 East Foster Avenue July 21, 2027 to July 7, 2028 $17520 inclusive Beds 12 Baths 8</div> --> -->
<p>Completely rented for 2027 to 2028</p>
</body></html>"""


def _rows_from_html(html, params):
    import http_extractors as HX
    real = HX.fetch
    HX.fetch = lambda url, timeout=30: html
    try:
        return HX.EXTRACTORS["text_rows"]("http://example.test/page.html", params)
    finally:
        HX.fetch = real


def test_strip_comments_drops_hidden_hendricks_and_trout_rents():
    patterns = [
        {"pattern": r"309 W Beaver Ave (?P<name>#\d) \((?P<m>June|July|August)\) \$(?P<price>[\d,]+)\.00 \d (?P<beds>\d) (?P<baths>[\d.]+)",
         "label": "Unit {name} (from {m})"},
        {"pattern": r"1210 N Atherton St #\d+ \$(?P<price>[\d,]+)\.00", "label": "1210 commented unit"},
        {"pattern": r"The Porch 234 - 240 East Foster Avenue .*?\$(?P<price>\d+) inclusive", "label": "Porch commented price"},
        {"pattern": r"Completely rented for (?P<term>20\d\d to 20\d\d)", "label": "The Porch (completely rented {term})"},
    ]
    hidden = _rows_from_html(HENDRICKS_AND_TROUT, {"patterns": patterns})
    assert any(r["base_rent"] == 17520 for r in hidden)
    assert any(r["base_rent"] == 775 for r in hidden)
    shown = _rows_from_html(HENDRICKS_AND_TROUT, {"strip_comments": True, "patterns": patterns})
    rents = [r["base_rent"] for r in shown]
    assert 2000 in rents and 17520 not in rents and 775 not in rents
    porch = next(r for r in shown if str(r["unit_or_floorplan_label"]).startswith("The Porch"))
    assert porch["base_rent"] == "" and porch["price_status"] == "not_publicly_listed"
    assert "2027 to 2028" in porch["unit_or_floorplan_label"]
    beaver = next(r for r in shown if r["unit_or_floorplan_label"] == "Unit #1 (from June)")
    assert beaver["beds"] == "2" and beaver["baths"] == "1" and beaver["base_rent"] == 2000


def test_yugo_rsc_null_price_stays_unpriced():
    import http_extractors as HX
    sold = ('{"id":"547763","name":"The Soho - Studio","bedroomCount":0,"bathroomCount":1,'
            '"priceFrom":null,"available":false,"cmsPriceValueFrom":"$undefined"}')
    priced = ('{"id":"2","name":"Beech Deluxe - 2 Bed, 3 Bath","bedroomCount":2,"bathroomCount":3,'
              '"priceFrom":{"amountMinor":189900,"currency":"USD"},"available":true,"cmsPriceValueFrom":"$undefined"}')
    html = "<script>self.__next_f.push([1," + json.dumps(sold + priced) + "])</script>"
    real = HX.fetch
    HX.fetch = lambda url, timeout=30: html
    try:
        rows = LA.yugo_rsc("https://yugo.com/en-us/example/rooms", {})
    finally:
        HX.fetch = real
    by = {r["unit_or_floorplan_label"]: r for r in rows}
    soho = by["The Soho - Studio"]
    assert soho["base_rent"] == "" and soho["availability"] == "SOLD OUT"
    assert soho["price_status"] == "not_publicly_listed" and soho["beds"] == 0
    beech = by["Beech Deluxe - 2 Bed, 3 Bath"]
    assert beech["base_rent"] == 1899 and beech["availability"] == "Available"
    assert beech["price_status"] == "listed" and beech["beds"] == 2


def test_penn_state_campus_and_fixed_pins():
    sys.path.insert(0, str(ROOT / "tools" / "rmr-building-publisher"))
    from publish_buildings import campus_ids
    assert campus_ids("penn_state")[0] == "psu"
    cfg = json.loads((ROOT / "data/penn_state/listing_config.json").read_text())
    by = {p["objectID"]: p for p in cfg["properties"]}
    for slug in ("1210-n-atherton-st", "123-w-nittany-ave", "126-e-fairmount-ave"):
        assert by[slug]["url"] == "http://www.noahsarkinvestments.com/properties.html"
        assert by[slug]["params"]["strip_comments"] is True
        assert by[slug]["backend"] == "text_rows"
    for slug in ("309-w-beaver-ave", "marvin-gardens"):
        assert by[slug]["url"] == "http://www.noahsarkinvestments.com/availability.html"
        assert by[slug]["params"]["strip_comments"] is True
    assert by["beaver-gardens"]["url"] == "http://beavergardens.com/Rates.html"
    assert by["beaver-gardens"]["backend"] == "text_rows"
    porch = by["the-porch"]
    assert porch["url"] == "https://trouthousing.com/index.html"
    assert porch["params"]["strip_comments"] is True
    assert porch["params"]["patterns"][0]["pattern"].startswith("Completely rented for")
    yugo = by["yugo-pinnacle-state-college"]
    assert yugo["backend"] == "yugo_rsc"
    assert yugo["url"] == "https://yugo.com/en-us/global/united-states-of-america/state-college-pa/pinnacle/rooms"
    holds = json.loads((ROOT / "data/penn_state/holds.json").read_text())
    assert len(holds) == 62
    for slug in ("1210-n-atherton-st", "123-w-nittany-ave", "126-e-fairmount-ave", "309-w-beaver-ave",
                 "marvin-gardens", "beaver-gardens", "the-porch", "yugo-pinnacle-state-college"):
        assert slug not in holds


def test_minnesota_gogetter_keeps_the_current_installment():
    cfg = json.loads((ROOT / "data/minnesota/listing_config.json").read_text())
    by = {p["objectID"]: p for p in cfg["properties"]}
    campus = json.loads((ROOT / "campuses/minnesota.json").read_text())
    assert campus["rmr_campus"] == "umn"
    pat = by["stadium-village-flats"]["params"]["patterns"][0]["pattern"]
    struck = "(img: 2 BEDROOM, 2 BATH (4 RESIDENTS)) 2 BEDROOM, 2 BATH (4 RESIDENTS)* 2 Bed 2 Bath $ 599 $ 499 per installment"
    one = "(img: 4 BEDROOM, 4 BATH) 4 BEDROOM, 4 BATH* 4 Bed 4 Bath $ 629 per installment"
    assert re.search(pat, struck, re.I).group("price") == "499"
    assert re.search(pat, one, re.I).group("price") == "629"
    for slug in ("44-north-apartments", "stadium-village-flats", "the-pavilion-on-berry", "venue-at-dinkytown"):
        assert by[slug]["params"]["fetch"] == "render"
        assert by[slug]["params"]["render_selector"] == ".floorplan-title"
        assert "installment" in by[slug]["params"]["note"]
    link = by["the-link-minneapolis"]["params"]
    assert link["urls"][0].endswith("/the-residences-at-link-minneapolis/conventional/")
    assert link["urls"][1].endswith("/the-link-minneapolis/student/")
    low = link["patterns"][1]["pattern"]
    glued = "Apply Now Sx1 B Bed / Bath Studio Room Type Private Total Monthly Leasing Price $1,330 x Sq. Ft 494"
    assert re.search(low, glued).group("name") == "Sx1 B"
    assert re.search(low, glued).group("price") == "1,330"
    tenth = by["600-10th-ave-apartments"]["params"]
    card = "(img: 600 10th Ave Apartments property image) Apartment 600 10th Ave Apartments 0-2 Beds $1,360 to - $1,563"
    got = re.search(tenth["patterns"][0]["pattern"], card)
    assert got.group("price") == "1,360" and got.group("price_hi") == "1,563"
    assert tenth["html_files"] == ["data/minnesota/chrome_pages/600-10th-ave-apartments.html"]
    assert "fetch" not in tenth
    import listing_adapters_extra as LX
    rows = LX.text_rows(by["600-10th-ave-apartments"]["url"], tenth)
    assert len(rows) == 1 and rows[0]["base_rent"] == 1360
    assert "1360" in rows[0]["availability"] and "1563" in rows[0]["availability"]


LYRIC_HEADINGS = """
One Bedroom A4 - 1 Bed - 1 Bath - 539 Sq. Ft. 4 Available One bedroom apartment. Starting at $2,281.00
Studio A1 - Studio - 1 Bath - 475- to 491 Sq. Ft. 2 Available Starting at $1,645.00
Townhome TH5 - 2 Bed - 2.25 Bath - 1,145 Sq. Ft. Call for details
One Bedroom A4 $2,281.00 to-$3,403.00/ month
"""


def test_lyric_heading_cards_and_empty_dom_stdout():
    rows = LA.rentcafe_heading_rows(LYRIC_HEADINGS)
    by = {r["unit_or_floorplan_label"]: r for r in rows}
    assert set(by) == {"One Bedroom A4", "Studio A1", "Townhome TH5"}
    a4 = by["One Bedroom A4"]
    assert a4["beds"] == "1" and a4["baths"] == "1" and a4["sqft"] == "539"
    assert a4["base_rent"] == 2281 and a4["price_status"] == "listed"
    assert a4["availability"] == "4 available"
    studio = by["Studio A1"]
    assert studio["beds"] == "0" and studio["sqft"] == "475" and studio["base_rent"] == 1645
    th5 = by["Townhome TH5"]
    assert th5["beds"] == "2" and th5["baths"] == "2.25" and th5["sqft"] == "1145"
    assert th5["base_rent"] == "" and th5["price_status"] == "not_publicly_listed"
    assert LA.rentcafe_heading_rows("Performing security verification Just a moment") == []
    empty = LA._dom_json("", "Cannot find module 'playwright'")
    assert empty["rows"] == [] and empty["status"].startswith("error:")
    assert "playwright" in empty["status"]
    parsed = LA._dom_json('noise\n{"status":"no_rows","rows":[],"text":"One Bedroom A4 1 Bed 1 Bath 539 Sq. Ft. 1 Available Starting at $2,281.00"}', "")
    assert parsed["status"] == "no_rows" and "One Bedroom A4" in parsed["text"]


def test_washington_campus_and_fixed_pins():
    import ssl
    sys.path.insert(0, str(ROOT / "tools" / "rmr-building-publisher"))
    from publish_buildings import campus_ids
    assert campus_ids("washington")[0] == "uw"
    cfg = json.loads((ROOT / "data/washington/listing_config.json").read_text())
    by = {p["objectID"]: p for p in cfg["properties"]}
    https = {
        "50th-roosevelt": "https://www.50throosevelt.com/",
        "muriel-s-landing": "https://www.murielslanding.com/floorplans/",
        "savanna-apartments": "https://savannaseattle.com/",
        "lavender-apartments": "https://www.lavenderapartments.com/floorplans.html",
        "viola-apartments": "https://www.violaseattle.com/floorplans.html",
        "lavita-apartments": "https://lavitaapartments.com/floor_plans/index.html",
        "heatherfield-apartments": "https://www.roofield.com/heatherfield-available",
    }
    for oid, url in https.items():
        assert by[oid]["url"] == url and by[oid]["url"].startswith("https://")
        assert by[oid]["backend"] == "text_rows"
    acacia = by["acacia-court-apartments"]
    assert acacia["url"] == "https://acaciaseattle.com/"
    assert acacia["params"]["insecure_tls"] is True
    assert all(u.startswith("https://acaciaseattle.com/apartments/floor-plans/") for u in acacia["params"]["urls"])
    assert len(acacia["params"]["urls"]) == 6
    # a private unverified context does not change the process default
    private = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    private.check_hostname = False
    private.verify_mode = ssl.CERT_NONE
    assert ssl.create_default_context().verify_mode == ssl.CERT_REQUIRED
    assert private.verify_mode == ssl.CERT_NONE
    gilman = by["gilman-apartments-u-district-student-housing-lakeview"]
    assert gilman["url"] == "https://www.thegilmanseattle.com/floorplans"
    assert "udistrictstudenthousing.com" not in gilman["url"]
    for oid, rel in (
        ("square-one-apartments", "data/washington/chrome_pages/square-one-apartments.html"),
        ("lane-apartments", "data/washington/chrome_pages/lane-apartments.html"),
    ):
        pin = by[oid]
        assert pin["backend"] == "equity_units" and pin["extractor_type"] == "http"
        assert pin["params"]["html_files"] == [rel]
        assert (ROOT / rel).is_file()
        assert not saved_html_banned(pin)
    sq = LA.HX.EXTRACTORS["equity_units"](by["square-one-apartments"]["url"], LA._abs_params(by["square-one-apartments"]["params"]))
    lane = LA.HX.EXTRACTORS["equity_units"](by["lane-apartments"]["url"], LA._abs_params(by["lane-apartments"]["params"]))
    sq_prices = sorted(r["base_rent"] for r in sq)
    lane_prices = sorted(r["base_rent"] for r in lane)
    assert len(sq) == 5 and sq_prices == [1695, 1883, 1995, 2039, 2559]
    assert all("Income" not in r["unit_or_floorplan_label"] for r in sq)
    assert sq[0]["price_basis"] == "listed_unit" and sq[0]["beds"] in ("0", "1", "2")
    assert len(lane) == 11 and lane_prices[0] == 1325 and lane_prices[-1] == 2890
    assert 1502 not in lane_prices  # MFTE studio
    assert all(r["price_status"] == "listed" for r in sq + lane)


# Visible "Starting at" rents on the 2026-12-18 box Chrome capture. The high
# side of a card's data-floorplan-price range is not the shown rent.
LYRIC_PRICED = {
    "Studio A1": ("0", "1", "475", 1650, "2 available"),
    "Studio A3": ("0", "1", "547", 1958, "1 available"),
    "One Bedroom A4": ("1", "1", "539", 2266, "4 available"),
    "One Bedroom C7": ("1", "1", "591", 2474, "1 available"),
    "One Bedroom Den C1": ("1", "1", "811", 3003, "3 available"),
    "Two Bedroom D3": ("2", "2", "972", 3524, "1 available"),
    "Townhome TH1 + Den": ("1", "1.5", "1022", 3600, "2 available"),
    "Two Bedroom D2": ("2", "1", "884", 3603, "1 available"),
    "Two Bedroom E9 - Upgraded": ("2", "2", "992", 4059, "1 available"),
}

LYRIC_COOKIE_CARD = """<!DOCTYPE html><html><head><title>The Lyric Floor Plans</title></head><body>
<div id="floorplans-container">
<div id="fp-container-1" class="fp-container">
  <h2 class="card-title">Studio A1</h2>
  <span class="nu nu-bed"></span>Studio
  <span class="nu nu-bathroom"></span>1<span>Bath</span>
  <span class="nu nu-area"></span>475-<span class="sr-only">to</span>491 Sq. Ft.
  <span class="fp-availability">2 Available</span>
  <img src="https://resource.rentcafe.com/image/upload/a1.jpg">
  <span class="font-weight-bold  mb-1 text-md">$1,650.00</span>
  <a data-floorplan-name="Studio A1" data-floorplan-price="1650 -1807"
     onclick="setGA4Cookie('GT', 'Studio A1', '0', '475', '491', '1650', '1807')">Apply</a>
</div>
<div id="fp-container-2" class="fp-container">
  <h2 class="card-title">Townhome TH5</h2>
  <span class="nu nu-bed"></span>2<span>Bed</span>
  <span class="nu nu-bathroom"></span>2.25<span>Bath</span>
  <span class="nu nu-area"></span>1,145 Sq. Ft.
  <span>Inquire for details</span>
  <span class="font-weight-bold  mb-1 text-md">Call for details</span>
  <a data-floorplan-name="Townhome TH5" data-floorplan-price="3566 -4689"
     onclick="setGA4Cookie('GT', 'Townhome TH5', '2', '1145', '1145', '3566', '4689')">Contact Us</a>
</div>
</div>
</body></html>"""


def test_lyric_chrome_page_does_not_fetch():
    """The floor-plans host 403s. The checked-in capture is the source, and the live URL is not opened."""
    import http_extractors as HX
    from locked_scrape import scrape_property
    rel = "data/washington/chrome_pages/the-lyric.html"
    mac = "/Users/elijahwangchen/FML_rebuild/" + rel
    url = "https://www.thelyriccapitolhill.com/floorplans"
    assert (ROOT / rel).is_file()
    assert is_checked_in_chrome_page(rel) and is_checked_in_chrome_page(mac)
    assert resolve_repo_file(mac) == str(ROOT / rel)
    cfg = json.loads((ROOT / "data/washington/listing_config.json").read_text())
    pin = next(p for p in cfg["properties"] if p["objectID"] == "the-lyric")
    assert pin["backend"] == "rentcafe_shown_cards" and pin["extractor_type"] == "http"
    assert pin["params"]["html_files"] == [rel]
    assert not saved_html_banned(pin)
    calls = []
    real = HX.fetch

    def boom(*args, **kwargs):
        calls.append(args)
        raise AssertionError("live fetch")

    HX.fetch = boom
    try:
        via_mac = LA.rentcafe_shown_cards(url, {"html_files": [mac]})
        missing = LA.rentcafe_shown_cards(url, {"html_files": ["data/washington/chrome_pages/missing-lyric.html"]})
        no_files = LA.rentcafe_shown_cards(url, {})
        rows, status, ok = scrape_property(pin)
        with tempfile.TemporaryDirectory() as td:
            page = Path(td) / "challenge.html"
            page.write_text("<html><title>Just a moment...</title><body>Performing security verification</body></html>")
            challenge = LA.rentcafe_shown_cards(url, {"html_files": [str(page)]})
            cookie = Path(td) / "cards.html"
            cookie.write_text(LYRIC_COOKIE_CARD)
            cookie_rows = LA.rentcafe_shown_cards(url, {"html_files": [str(cookie)]})
    finally:
        HX.fetch = real
    assert calls == []
    assert missing == [] and no_files == [] and challenge == []
    _assert_lyric_rows(via_mac)
    _assert_lyric_rows(rows)
    assert status == "ok" and ok
    by = {r["unit_or_floorplan_label"]: r for r in cookie_rows}
    assert set(by) == {"Studio A1", "Townhome TH5"}
    assert by["Studio A1"]["base_rent"] == 1650 and by["Studio A1"]["sqft"] == "475" and by["Studio A1"]["beds"] == "0"
    th5 = by["Townhome TH5"]
    assert th5["base_rent"] == "" and th5["price_status"] == "not_publicly_listed"
    assert th5["beds"] == "2" and th5["baths"] == "2.25" and th5["sqft"] == "1145"
    assert 3566 not in {r["base_rent"] for r in cookie_rows}
    studio = next(r for r in rows if r["unit_or_floorplan_label"] == "Studio A1")
    conv = LA.convert(studio, {"backend": "rentcafe_shown_cards", "url": url}, lambda *a: "per_unit", "apartment")
    assert conv["name"] == "Studio A1" and conv["beds"] == 0 and conv["baths"] == 1
    assert conv["sqft"] == 475 and conv["price_min"] == 1650 and conv["price_basis"] == "base"
    assert "a1_491" in conv["layout_image_url"]


def _assert_lyric_rows(rows):
    assert len(rows) == 36
    by = {r["unit_or_floorplan_label"]: r for r in rows}
    assert len(by) == 36
    priced = [r for r in rows if r["price_status"] == "listed"]
    unpriced = [r for r in rows if r["price_status"] != "listed"]
    assert len(priced) == 9 and len(unpriced) == 27
    assert set(r["unit_or_floorplan_label"] for r in priced) == set(LYRIC_PRICED)
    for name, (beds, baths, sqft, rent, avail) in LYRIC_PRICED.items():
        r = by[name]
        assert r["beds"] == beds and r["baths"] == baths and r["sqft"] == sqft
        assert r["base_rent"] == rent and r["price_basis"] == "base"
        assert r["availability"] == avail
        assert r["layout_image_url"].startswith("https://resource.rentcafe.com/")
    assert min(r["base_rent"] for r in priced) == 1650
    assert max(r["base_rent"] for r in priced) == 4059
    assert by["Studio A1"]["base_rent"] == 1650
    assert by["Two Bedroom E9 - Upgraded"]["base_rent"] == 4059
    for r in unpriced:
        assert r["base_rent"] == "" and r["price_basis"] == ""
        assert r["availability"] == "card shows no price (call for details)"
        assert r["price_status"] == "not_publicly_listed"
    # tour-cookie highs on Call for details cards are not rents
    assert 3566 not in {r["base_rent"] for r in rows}
    assert 5169 not in {r["base_rent"] for r in rows}


SWEETWATER_HOME = """
<div class="unit-type"><h3>The Hoxton</h3><p>5 BR • 5 BA</p><p>1566 SF</p><p>Starting at $1,519</p></div>
<ul>
  <li class="floorplan-column">The Hoxton</li>
  <!-- <li class="sqft-column">0413/A</li> -->
  <li class="unit-column">Signature</li>
  <li class="price-column">&#36;1519</li>
  <li class="floorplan-column">The Hoxton</li>
  <li class="unit-column">Signature, En-Suite</li>
  <li class="price-column">&#36;1549</li>
</ul>
<div class="unit-type"><h3>The Stoneleigh</h3><p>2 BR • 2 BA</p><p>728 SF</p><p>Sold Out</p></div>
<ul>
  <li class="floorplan-column">The Stoneleigh</li>
  <li class="unit-column">Signature</li>
  <li class="price-column">&#36;1839</li>
  <li class="floorplan-column">The Stoneleigh</li>
  <li class="unit-column">2 Bed Spaces</li>
  <li class="price-column">&#36;3678</li>
</ul>
"""

CROSSING_CARDS = """
<h2>Today's Rates, By Floor Plan</h2>
<h3 class="floorplan__title">4x4 Oak</h3>
<p class="floorplan__details">4 Bed | 4 Bath | 1,388 sq. ft.</p>
<p class="floorplan__rate">Starting at $485/mo</p>
<h3 class="floorplan__title">3x3 Maple</h3>
<p class="floorplan__details">3 Bed | 3 Bath | 1,311 sq. ft.</p>
<p class="floorplan__rate">Starting at $765/mo</p>
<p>No floorplans match your search criteria.</p>
"""

LENOX_ONE = """
<h1>One Bedroom Apartments</h1>
<p><b>Size: </b> Approximately 620 square feet</p>
<p>Please call 352-377-1633 for rates</p>
<img src="../siteimages/layout%201bdr.jpg" alt="">
<div class="text">1 Bedroom - Patio</div>
"""


def test_florida_rmr_campus_and_merged_lockwood_id():
    sys.path.insert(0, str(ROOT / "tools" / "rmr-building-publisher"))
    from publish_buildings import campus_ids
    assert campus_ids("florida")[0] == "uf"
    ids = json.loads((ROOT / "data/florida/publish/rmr_ids.json").read_text())
    assert ids["lockwood-villas"] is None
    assert ids["rockwood-villas-condominiums"] == 6302
    cfg = json.loads((ROOT / "data/florida/listing_config.json").read_text())
    by = {p["objectID"]: p for p in cfg["properties"]}
    assert by["cottage-grove-at-gainesville"]["url"].startswith("https://www.cottagegroveatgainesville.com/")
    assert by["alight-gainesville"]["backend"] == "ion_wp_rates"
    assert by["alight-gainesville"]["params"]["render"] is True
    assert by["alight-gainesville"]["params"]["name_from"] == "big_label"
    assert by["sweetwater-gainesville"]["url"] == "https://sweetwatergainesville.com/"
    assert by["sweetwater-gainesville"]["params"]["strip_comments"] is True
    assert "prospectportal" not in by["sweetwater-gainesville"]["url"]
    assert by["third-place-at-midtown"]["backend"] == "appfolio_units"
    assert "swamprentals" not in by["third-place-at-midtown"]["url"]
    assert by["lenox-corner"]["params"]["fetch"] == "render"
    assert by["the-crossing-at-santa-fe"]["params"]["patterns"][0]["pattern"].startswith("(?P<name>\\d+x\\d+")
    assert by["the-seaboard-apartments"]["backend"] == "range_fallback"
    assert by["southwood"]["url"] == "https://www.bantaproperties.com/Southwood"


def test_cmd_plan_skips_null_merged_id():
    import argparse
    import importlib.util
    path = ROOT / "tools" / "rmr-building-publisher" / "publish_buildings.py"
    spec = importlib.util.spec_from_file_location("publish_buildings_null_id", path)
    PB = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(PB)
    tmp = Path(tempfile.mkdtemp())
    data = tmp / "data" / "florida"
    (data / "out").mkdir(parents=True)
    (data / "publish").mkdir(parents=True)
    (data / "out" / "buildings.json").write_text("[]")
    (data / "publish" / "rmr_ids.json").write_text(json.dumps({
        "lockwood-villas": None, "rockwood-villas-condominiums": 6302,
    }))
    units = data / "out" / "units_2026-12-18.json"
    units.write_text(json.dumps([{
        "property_objectID": "rockwood-villas-condominiums", "name": "Unit 1", "beds": 2, "baths": 2,
        "sqft": 900, "price_min": 1400, "price_max": 1400, "availability": "Available",
        "source_url": "https://example.com/listings",
    }]))
    seen = []

    class FakeMCP:
        def call(self, name, args):
            seen.append(args["id"])
            assert args["id"] == 6302
            return {"building": {"name": "Rockwood Villas Condominiums"}, "revision": 1,
                    "profile": {"floorPlans": {}, "gallery": [], "image": None}}

    PB.ROOT = tmp
    PB.HERE = tmp / "publisher"
    PB.campus_ids = lambda campus: ("uf", data)
    PB.mcp = lambda: FakeMCP()
    PB.time.sleep = lambda _s: None
    PB.cmd_plan(argparse.Namespace(campus="florida", units=str(units), only=None, no_photos=True))
    assert seen == [6302]


def test_sweetwater_card_options_skip_commented_unit_numbers():
    rows = _rows_from_html(SWEETWATER_HOME, {
        "strip_comments": True,
        "card_head": r"(?P<name>The [A-Z][a-z]+) (?P<beds>\d) BR • (?P<baths>\d) BA (?P<sqft>[\d,]+) SF (?P<status>Starting at \$(?P<price>[\d,]+)|Sold Out)",
        "card_option": r"(?P<name>The [A-Z][a-z]+) (?P<option>Signature(?:, [^$]{1,80})?|2 Bed Spaces) \$(?P<price>[\d,]+)",
    })
    by = {r["unit_or_floorplan_label"]: r for r in rows}
    assert set(by) == {
        "The Hoxton (Signature)", "The Hoxton (Signature, En-Suite)",
        "The Stoneleigh (Signature)", "The Stoneleigh (2 Bed Spaces)",
    }
    assert by["The Hoxton (Signature)"]["base_rent"] == 1519
    assert by["The Hoxton (Signature)"]["beds"] == "5" and by["The Hoxton (Signature)"]["sqft"] == "1566"
    assert by["The Hoxton (Signature, En-Suite)"]["base_rent"] == 1549
    assert by["The Stoneleigh (2 Bed Spaces)"]["base_rent"] == 3678
    assert "Sold Out" in by["The Stoneleigh (Signature)"]["availability"]
    assert "0413" not in json.dumps(rows)


def test_crossing_named_cards_and_lenox_sizes():
    rows = _rows_from_html(CROSSING_CARDS, {
        "section": ["Today's Rates", "No floorplans match"],
        "patterns": [{
            "pattern": r"(?P<name>\d+x\d+\s+[A-Za-z]+) (?P<beds>\d) Bed \| (?P<baths>\d) Bath \| (?P<sqft>[\d,]+) sq\. ft\. Starting at \$(?P<price>[\d,]+)/mo",
        }],
    })
    by = {r["unit_or_floorplan_label"]: r for r in rows}
    assert set(by) == {"4x4 Oak", "3x3 Maple"}
    assert by["4x4 Oak"]["base_rent"] == 485 and by["4x4 Oak"]["beds"] == "4" and by["4x4 Oak"]["sqft"] == "1388"
    assert by["3x3 Maple"]["base_rent"] == 765 and by["3x3 Maple"]["baths"] == "3"
    one = _rows_from_html(LENOX_ONE, {
        "patterns": [{
            "pattern": r"Approximately (?P<sqft>\d+) square feet.{0,900}?1 Bedroom - Patio",
            "beds": "1", "label": "1 Bedroom, {sqft} sq ft",
            "image": "https://lenoxcorner.com/siteimages/layout%201bdr.jpg",
        }],
        "note": "call for rates",
    })
    assert one[0]["unit_or_floorplan_label"] == "1 Bedroom, 620 sq ft"
    assert one[0]["beds"] == "1" and one[0]["sqft"] == "620" and one[0]["base_rent"] == ""
    assert one[0]["layout_image_url"].endswith("layout%201bdr.jpg")
    assert "377-1633" not in str(one[0]["base_rent"])


def test_past_rentals_rebuilds_a_missing_platinum_cache():
    """A fresh clone has no gitignored data/fiu/cache/platinum/area.json. The miss rebuilds once and the next building reuses it."""
    import listing_adapters_extra as X
    X._PAST.clear()
    X._PAST_ERR.clear()
    X._PAST_BUILDING.clear()
    calls = {"n": 0}

    def rebuild(dest, delay=10, post=None, guest=None):
        calls["n"] += 1
        data = {"read": "2026-12-18", "listing_url": X.PLATINUM_LISTING_URL, "rows": [{
            "status": "Rented/Leased", "close_date": "06/01/2026", "address": "1121 SW 105th Ave 308",
            "price": 1800, "sqft": 900, "halfbaths": 0, "bathrooms": 2, "bedrooms": 2,
            "orig_mls_number": "A1", "city": "Miami"},
            {"status": "Rented/Leased", "close_date": "06/01/2026", "price": 7000, "city": "Sweetwater"}]}
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(data))
        return data

    orig_path, orig_rebuild = X._history_path, X.rebuild_platinum_area
    folder = Path(tempfile.mkdtemp()) / "platinum"
    try:
        X._history_path = lambda rel: folder / "area.json"
        X.rebuild_platinum_area = rebuild
        want = {X.addr_key("1121 SW 105 AVE")}
        rows = X.past_rentals(want, "data/fiu/cache/platinum/area.json")
        assert calls["n"] == 1 and len(rows) == 1
        assert rows[0]["base_rent"] == 1800 and rows[0]["price_status"] == "past_rent"
        assert "not available now" in rows[0]["availability"]
        assert (folder / "area.json").is_file()
        again = X.past_rentals(want, "data/fiu/cache/platinum/area.json")
        assert calls["n"] == 1 and again[0]["base_rent"] == 1800
    finally:
        X._history_path = orig_path
        X.rebuild_platinum_area = orig_rebuild
        X._PAST.clear()
        X._PAST_ERR.clear()
        X._PAST_BUILDING.clear()


def test_rebuild_platinum_area_keeps_facts_and_drops_agent_fields():
    import listing_adapters_extra as X
    dest = Path(tempfile.mkdtemp()) / "area.json"
    seen = []

    def post(uuid, token, body):
        seen.append((uuid, token, body["page"]))
        assert token == "guest-token"
        return {"total": 1, "results": [{
            "address": "840 SW 105th Ave 318", "city": "Miami", "status": "Rented/Leased", "sale_type": "Sold",
            "price": 1600, "bedrooms": 1, "bathrooms": 1, "halfbaths": 0, "sqft": 700, "close_date": "03/01/2026",
            "orig_mls_number": "A11500932", "image": "https://images.example/a.jpg",
            "listing_agent": "Do Not Store", "description": "Do Not Store", "listing_office_phone": "555"}]}

    data = X.rebuild_platinum_area(dest, delay=0, post=post, guest=lambda: ("uuid-1", "guest-token"))
    assert seen == [("uuid-1", "guest-token", 1)]
    row = data["rows"][0]
    assert row["orig_mls_number"] == "A11500932" and row["price"] == 1600
    assert "listing_agent" not in row and "description" not in row and "listing_office_phone" not in row
    assert data["listing_url"] == X.PLATINUM_LISTING_URL
    assert json.loads(dest.read_text())["rows"] == data["rows"]


def test_platinum_history_splits_a_box_over_400():
    """The sold search stops paging a box after about nine pages. A total over 400 is split, and the short file is not the cache."""
    import listing_adapters_extra as X
    dest = Path(tempfile.mkdtemp()) / "area.json"
    calls = []

    def post(uuid, token, body):
        calls.append(body["bounds"])
        n, w, s, e = (float(x) for x in body["bounds"].split(","))
        full = abs((n - s) - (X.PLATINUM_BOX[2] - X.PLATINUM_BOX[0])) < 1e-6
        if full:
            return {"total": 800, "results": [{"address": "root", "orig_mls_number": "ROOT", "status": "Sold", "price": 1}]}
        return {"total": 1, "results": [{
            "address": "1121 SW 105th Ave", "city": "Miami", "status": "Rented/Leased", "price": 1500,
            "orig_mls_number": body["bounds"], "close_date": "06/01/2026", "sqft": 800, "bedrooms": 2, "bathrooms": 1}]}

    data = X.rebuild_platinum_area(dest, delay=0, post=post, guest=lambda: ("u", "t"))
    assert len(calls) == 5   # the full box, then four quadrants
    assert all(r["orig_mls_number"] != "ROOT" for r in data["rows"])
    assert len(data["rows"]) == 4


def test_inventory_models_image_base_uses_myrazz():
    """Razz /models cards name ucarecdn uuids. That host 404s; the page's own host is images.myrazz.com (Valencia, Landmark)."""
    html = ('<script>"models":[{"id":"a1_p1","label":"A1 Phase 1","beds":1,"baths":1,'
            '"sqft":{"min":680},"rent":{"min":2196,"max":2196},'
            '"images":[{"uuid":"ad79c5c4-5b41-46eb-a564-58797b87c196"}]}]</script>')
    orig = LA.HX.fetch
    try:
        LA.HX.fetch = lambda url: html
        rows = LA.HX.EXTRACTORS["inventory_models"](
            "https://www.thelandmarksouth.com/models",
            {"image_base": "https://images.myrazz.com/uc-image/"})
    finally:
        LA.HX.fetch = orig
    assert len(rows) == 1
    assert rows[0]["base_rent"] == 2196
    assert rows[0]["layout_image_url"] == "https://images.myrazz.com/uc-image/ad79c5c4-5b41-46eb-a564-58797b87c196/"
    assert "ucarecdn.com" not in rows[0]["layout_image_url"]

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
