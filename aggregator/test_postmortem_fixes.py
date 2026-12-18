#!/usr/bin/env python3
"""Offline checks for the 2026-12-14 pricing postmortem fixes (price_fallback.py, common.is_locator,
enrich_site.pick_seed). No network."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import listing_adapters as LA  # noqa: E402  (sets HX.UA, registers range_fallback)
import price_fallback as PF  # noqa: E402
from common import is_ils, is_locator  # noqa: E402
from enrich_site import own_domain, pick_seed  # noqa: E402


def lows(text):
    return sorted(h["lo"] for h in PF.scan_text(" ".join(text.split())))


def test_range_reads_stated_rents():
    assert lows("1 Bedroom Button 2 Bedroom Button Terms Rent $925 - $1125 Deposit $500 Application $85") == [925]
    assert lows("Smart rates of $849.00 per room, subject to change") == [849]
    assert lows("1 & 2 bedroom flat apartments starting at $665.00/month Close to Ohio State") == [665]
    assert lows("*Studios as low as $899/ One Bedrooms as low as $1139 Utilities Included") == [899, 1139]
    assert lows("Rentals can range from around $1,800 per month to $2,500 per month") == [1800]
    assert lows("B1 2 Bed | 2 Bath | 950 Sq. Ft. $1,299") == [1299]


def test_range_guards_false_prices():
    for t in ("Security deposit $500 per month", "Application fee $350", "Pet rent $350/month", "Parking $450 per month",
              "Save $1,000 on your first month", "Get up to $1,500 off", "$1,000 off rent!", "Listed for $539,500",
              "Price $346.50 / Sq.Ft. rent", "Rent from $250", "Rent from $7,500", "I paid $900 a month and loved it",
              "Pre-Leasing 2019 - 2020 Availability: Unit #202 - 2 Bed / 1 Bath - $1,695",
              "$500 Starting at $1,299", "Was $1,400 per month", "Utilities $200 per month", "HOA dues $400 per month",
              "2 beds, 1 bath Hyde Park $475", "Average rent in Tempe $1,450 per month"):
        assert PF.scan_text(t) == [] or lows(t) == [1299], t
    # a multi-listing page (three street addresses) yields nothing
    multi = ("101 Main St rent $900/mo. 202 Oak Ave rent $950/mo. 303 Elm Dr rent $1,000/mo.")
    assert PF.scan_text(multi) == []


def test_rows_per_bed_type_and_basis():
    t = ("A1 Studio • 1 Bath 400 Square Foot Rates as low as: $1,190 View Details "
         "B1 2 Bedroom • 2 Bath 1250 Square Foot Rates as low as: $1,020 View Details "
         "B3 2 Bedroom • 2 Bath 1300 Square Foot Rates as low as: $980 View Details")
    rows = PF.rows_from_texts([(t, "https://x/floor-plans")])
    by = {r["beds"]: r for r in rows}
    assert by["0"]["base_rent"] == 1190 and by["0"]["price_basis"] == "advertised_from"
    assert by["2"]["base_rent"] == 980
    r = PF.rows_from_texts([("Terms Rent $925 - $1125 Deposit $500", "u")])[0]
    assert r["price_basis"] == "advertised_range" and "advertised range $925-$1125" in r["availability"]
    conv = LA.convert(r, {"backend": "range_fallback", "url": "u"}, lambda *a: "per_unit", "apartment")
    assert conv["price_min"] == 925 and conv["price_max"] == 1125


def test_locators():
    assert is_locator("https://www.407apartments.com/riverwind-apartments")
    assert not is_ils("https://www.407apartments.com/riverwind-apartments")
    assert is_locator("https://x.example", "Aggieland Apartment Finders")
    for u in ("https://www.apartments.com/x", "https://www.apartmentfinder.com/x", "https://www.zillow.com/x",
              "https://www.rent.com/x", "https://www.apartmentlist.com/x", "https://hotpads.com/x", "https://www.zumper.com/x"):
        assert is_ils(u) and not is_locator(u), u
    assert not is_locator("https://www.riverwindapts.net/")


def test_hop_routes_known_portals():
    r = PF.route("https://summerlinatwinterpark.securecafe.com/onlineleasing/summerlin-at-winter-park-apartments/guestlogin.aspx")
    assert r["backend"] == "rentcafe_fp_detail" and r["url"].endswith("/floorplans.aspx")
    assert PF.route("https://sns.myresman.com/Portal/Applicants/Availability?a=1550&p=abc")["backend"] == "resman_portal"
    assert PF.route("https://clerelpm.mriprospectconnect.com/210")["url"].endswith("/Search/Index/210")
    assert PF.route("https://avalon-park-tc1.myrazz.site/")["url"].endswith("/models")
    assert PF.route("https://oll-leasing.loftliving.com/oll/?siteId=4021219")["backend"] == "realpage_oll"
    assert PF.route("https://www.livephoenixorlando.com/orlando/the-phoenix-orlando/conventional/")["backend"] == "entrata_fp_cards"
    html = ('<a href="https://x.securecafe.com/residentservices/x/userlogin.aspx">Resident Portal</a>'
            '<a href="https://www.apartments.com/x">Apartments.com</a>'
            '<a href="/lease/">Lease</a><a href="/files/Brochure.pdf">Property Brochure</a>'
            '<a href="https://www.407apartments.com/x">Locator</a>')
    tg = PF.hop_targets({"home": html}, {"pages": {"home": "https://own.example/"}})
    assert [u for u, _w in tg["pages"]] == ["https://own.example/lease/"]
    assert [u for u, _w in tg["pdfs"]] == ["https://own.example/files/Brochure.pdf"]
    assert tg["routes"] == [] and tg["portal_links"] == []


def test_no_public_pricing_evidence():
    ev = PF.evidence([("Floor plans A1 1 Bed Call for pricing Schedule a tour", "https://x/floor-plans")], [])
    assert ev["valid"] and "Call for pricing" in ev["quote"]
    assert not PF.evidence([("Call for pricing", "u")], ["https://x.securecafe.com/onlineleasing/x/"])["valid"]
    assert not PF.evidence([("Beautiful homes near campus", "u")], [])["valid"]


def test_layout_qc():
    page = "".join(f'<img src="/wp-content/uploads/floorplan-{n}.png" alt="Plan {n}">' for n in ("A1", "B1", "C1"))
    rows = [{"name": "2 bed / 2 bath"}, {"name": "1 bed / 1 bath"}]
    assert any("rows_have_no_plan_names" in f for f in PF.layout_qc(rows, {"floorplans": page}))
    assert PF.layout_qc([{"name": "A1"}, {"name": "B1"}], {"floorplans": page}) == []
    assert any("named_plans_on_page" in f for f in PF.layout_qc([], {"floorplans": page}))


def test_own_domain_preferred():
    b = {"canonical_name": "The Cleo Tempe"}
    seed = "https://www.mark-taylor.com/apartments/az/tempe/the-cleo/"
    cands = [seed, "Thecleotempe.com", "https://www.thefredricktempe.com/"]
    assert own_domain("Thecleotempe.com", ["cleo"]) and not own_domain(seed, ["cleo"])
    s, rule = pick_seed({}, b, seed, cands, ["cleo"])
    assert rule == "own_domain_preferred" and "thecleotempe.com" in s.lower()
    assert pick_seed({}, dict(b, website_locked=True), seed, cands, ["cleo"]) == (seed, None)
    s, rule = pick_seed({}, {"canonical_name": "Riverwind"}, "https://www.407apartments.com/riverwind",
                        ["https://www.407apartments.com/riverwind", "http://www.riverwindapts.net/"], ["riverwind"])
    assert s.startswith("http://www.riverwindapts.net") and rule


def test_hop_skips_application_and_form_pages():
    """Elijah 2026-12-15: never open application / sign-in / contact pages; floor plans first, Apply last and only on a
    floor-plan / availability URL; a fetched form page with no price is dropped."""
    home = ("<a href='https://x.prospectportal.com/Apartments/module/application_authentication/'>Apply Now</a>"
            "<a href='/apply'>Apply</a><a href='/contact-us'>Contact</a><a href='/schedule-a-tour'>Schedule a Tour</a>"
            "<a href='/resident-login'>Residents</a><a href='/guestcard'>Availability</a>"
            "<a href='https://x.prospectportal.com/Apartments/module/property_info/'>Apply</a>"
            "<a href='/pricing'>Pricing</a><a href='/specials'>Rates</a>"
            "<a href='/floorplans/apply-today'>Apply</a>"
            "<iframe src='https://my.matterport.com/show/?m=abc'></iframe>")
    meta = {"seed": "https://www.thebuilding.com/", "pages": {"home": "https://www.thebuilding.com/"}}
    t = PF.hop_targets({"home": home}, meta, None, {"canonical_name": "The Building"})
    urls = [u for u, _w in t["pages"]]
    for bad in ("application_authentication", "/apply", "contact", "schedule", "resident", "guestcard", "matterport"):
        assert not any(bad in u and "floorplans" not in u for u in urls), (bad, urls)
    assert urls[0].endswith(("/property_info/", "/pricing")), urls
    assert urls.index("https://www.thebuilding.com/specials") > urls.index("https://www.thebuilding.com/pricing")
    assert "https://www.thebuilding.com/floorplans/apply-today" not in urls        # /apply... path is a form
    assert PF.form_page("<form><input type='email' name='email'><input type='password'></form>Sign in")
    assert PF.form_page("<form><input type=email></form> Apply today, tell us about you")
    assert not PF.form_page("<form><input type=email></form> 1 Bed from $1,199 / month")
    assert not PF.form_page("<div>Floor plans A1 1 bed 1 bath</div>")


def test_locked_pins_skip_the_refresh_fallback():
    """Every locked pin of every campus: no range fallback at refresh (no opt-in set today), even with no rows."""
    import json
    from refresh_listings import range_fallback_mode
    root = Path(__file__).resolve().parent.parent / "data"
    n = 0
    for f in root.glob("*/listing_config.json"):
        for p in json.loads(f.read_text())["properties"]:
            if p.get("locked"):
                n += 1
                assert range_fallback_mode(p, [], "ok") is None, p["objectID"]
                assert range_fallback_mode(p, [{"unit_or_floorplan_label": "(extraction failed)"}], "no rows") is None
    assert n > 500
    assert range_fallback_mode({"locked": True, "params": {"range_fallback": True}, "backend": "x"}, [], "ok") == "apply"
    assert range_fallback_mode({"backend": "text_rows"}, [], "ok") == "apply"
    assert range_fallback_mode({"backend": "no_public_pricing"}, [], "ok") == "check"
    assert range_fallback_mode({"backend": "x"}, [{"unit_or_floorplan_label": "A1", "base_rent": 900}], "ok") is None


def test_westside_page_drops_stub_and_reads_gallery():
    import http_extractors as HX
    import listing_adapters_extra as X
    items = ["1195/Month (1BR/1BA)", "Full Unit", "450 Sq Ft", "1350/Month (1BR/1BA)", "Furnished", "450 Sq Ft"]
    assert X._westside_descriptor(items, 1350, "1") == "Furnished"
    html = (
        '<a href="https://www.westsidegroup.com/wp-content/uploads/hyde-park-court-1br-floor-tour.webp">'
        '<a href="https://www.westsidegroup.com/wp-content/uploads/hyde-park-court-2br-floor-tour.webp">'
        '<a href="https://www.westsidegroup.com/wp-content/uploads/elementor/thumbs/hyde-park-court-1br-floor-tour.webp">'
    )
    plans = X._westside_plan_images(html)
    assert plans == [
        "https://www.westsidegroup.com/wp-content/uploads/hyde-park-court-1br-floor-tour.webp",
        "https://www.westsidegroup.com/wp-content/uploads/hyde-park-court-2br-floor-tour.webp",
    ]
    assert "1br" in X._westside_plan_for(plans, "1")
    page = """
    <section class="floor-plan-group-item">
      <div class="floor-plan-info-container">
        <div class="floor-plan-title">1 Bed • 1 Bath</div>
        <div>550 ft<sup>2</sup></div>
      </div>
      <div class="floor-plan-table-unit-row">
        <div class="flex-7"><div class="flex-row">
          <div class="floor-plan-table-unit-col">Furnished One Bedroom</div>
          <div class="floor-plan-table-unit-col">$1,495</div>
          <div class="floor-plan-table-unit-col">Available Jan 1st, 2027</div>
        </div></div>
      </div>
      <div class="floor-plan-table-unit-row inactive">
        <div class="flex-7"><div class="flex-row">
          <div class="floor-plan-table-unit-col">926 E. Dean Keeton</div>
          <div class="floor-plan-table-unit-col">$1,095</div>
          <div class="floor-plan-table-unit-col">Rented</div>
        </div></div>
      </div>
    </section>
    """
    url = "https://example.test/tower"
    HX._FETCH_CACHE[url] = page
    try:
        assert X.rentable_units(url, {}) == [] or False
    except RuntimeError as e:
        assert "owner_ok" in str(e)
    rows = X.rentable_units(url, {"owner_ok": "test"})
    assert [(r["unit_or_floorplan_label"], r["base_rent"], r["sqft"], r["availability"], r["price_status"]) for r in rows] == [
        ("Furnished One Bedroom", 1495, "550", "Available Jan 1st, 2027", "listed"),
        ("926 E. Dean Keeton", 1095, "550", "Rented", "not_publicly_listed"),
    ]
    assert rows[0]["layout_image_url"] == ""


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
