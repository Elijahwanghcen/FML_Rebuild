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
