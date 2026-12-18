"""More listing adapters (Ohio State build, 2026-12-14). Each one is a new backend name only: nothing here changes an
existing adapter. Registered into http_extractors.EXTRACTORS when listing_adapters is imported (last line there), so
_run(), locked_scrape and the refresh call them like any other HTTP backend. Opt-in by config only: detect() does not
propose them.

| backend | site type | where the data is |
|---|---|---|
| entrata_fp_cards | Entrata portal, 2026 "fp-card / inner-card-container" template ("1 Bed / 1 Bath — 721 sq. ft",
|                  | "Starting from $1,583 per month") and the "fp-row" list template whose plan name is only in the
|                  | name link. entrata_pp (synced dom_extract.js) returns these plans with no beds/price or no name. |
|                  | Plain HTTP first (entratasnipit.<site> answers 200), the rendered page when walled (403). |
| thrive_unit_cards | thrivecos.com community pages | server-rendered div.unit-card[data-floorplan-name] |
| rentpress_json | RentPress WordPress plugin (#rentpress-app data-floorplans JSON) | params.property_name picks one community of a
|                | multi-property site (thegrandviewcollection.com: Essex / Fairfax / Langham) |
| g5_graphql_floorplans | G5 sites | POST inventory.g5marketingcloud.com/graphql apartmentComplex(locationUrn) floorplans
|                       | (rateDisplay / startingRate); the synced g5_sniff reads only priceType min_rent and gets no prices |
| data_plan_cards | hand-built sites with li[data-plan-id][data-price] cards (theurbanohio.com) | data attributes |
| rentcafe_fp_detail | old RentCafe property template: FP_Detail tabs with data-selenium-id Bed_n/Bath_n/Sqft_n/Rent_n |
|                    | rendered page (RentCafe 403s plain HTTP); params.extra_urls for a second RentCafe property |
| jsonld_floorplan_offers | schema.org FloorPlan objects carrying their own "offers": {"price"} (harborgroupmanagement.com);
|                         | jsonld_floorplans drops the price and jsonld_offers wants Offer.itemOffered |
| name_stack_cards | Duda-style tables printing one fact per line: Name / 1 Bedroom / 1 Bathroom / 610 Sq Ft / $1425 / mo |

Second-pass priced sources (ASU / UCF / Ohio State, 2026-12-14; bottom of this file):
| text_rows | small sites, prose or simple cards; text_regex-style patterns + label / price_basis / note, fetch http,
|           | render, auto or pdf_ocr (pdftoppm + tesseract), prefer / fallback specs, "(no active listings)" row |
| sierra_idx_listings | Sierra Interactive IDX saved search of a local brokerage (kennethjamesrealty.com) |
| weichert_listings | weichert.com neighborhood for-rent page, data-listing JSON per card |
| realtor_unit_pages | single-unit MLS pages of local brokerages (floridahomegrouprealty.com, houseswithhart.net) |
| udr_floorplans | udr.com floor-plans page, inline "floorPlans":[...] with units and lowestRent |
| resman_portal | ResMan applicant portal availability page (rent printed without "$") |
| rates_table_rows | university rate page of plain tables with a Community column (housing.ucf.edu/rates/) |
| krg_units | krgre.com community page, one card per available unit |
| zrs_fp_cards | ZRS / Yardi CMS (zrs2019) article[data-fp] cards, every bedroom tab; base + fees = total |

Third pass (ASU / UCF / OSU, 2026-12-14):
| mri_prospectconnect | MRI ProspectConnect availability search (POST /Search/Search): unit types, monthly rent range, plan image |
| text_rows (added) | fetch "pdf_text" (PDF text layer, OCR fallback) and params.pdf_link (follow the site's link to the PDF) |
| equity_units | Equity Residential property page (ea5-unit cards). The shown rent is the unfurnished span.pricing
|              | with ng-show="true". A struck span and the furnished $0 are not the rent. params.html_files is a
|              | checked-in chrome_pages capture; when that file exists the live URL is not requested (Cloudflare 403). |
"""
import csv
import html as _html
import io
import json
import re

import http_extractors as HX


def _rendered(url):
    import listing_adapters as LA
    return LA._rendered(url)


def _fetch_or_render(url, need):
    """Plain HTTP, then the rendered page when the marker `need` is missing or the fetch fails (403 wall)."""
    try:
        h = HX.fetch(url)
    except Exception:
        h = ""
    if need not in (h or ""):
        h = _rendered(url)
    return h or ""


def _t(el):
    return " ".join(el.text_content().split()) if el is not None else ""


def _first(el, xp):
    r = el.xpath(xp)
    return r[0] if r else None


def _cls(name):
    return f"contains(concat(' ', normalize-space(@class), ' '), ' {name} ')"


def _beds(s):
    s = s or ""
    if re.search(r"\bstudio\b", s, re.I):
        return "0"
    m = re.search(r"(\d+)\s*(?:bed|bd|br)", s, re.I)
    return m.group(1) if m else ""


def _baths(s):
    m = re.search(r"(\d+(?:\.\d)?)\s*(?:bath|ba)\b", s or "", re.I)
    return m.group(1) if m else ""


def _sqft(s):
    m = re.search(r"([\d,]{3,6})(?:\s*[-–]\s*[\d,]{3,6})?\s*(?:sq\.?\s*ft|sqft|sf\b|ft²|square feet)", s or "", re.I)
    return m.group(1).replace(",", "") if m else ""


def _price(s):
    m = re.search(r"\$\s?([\d,]{3,6})(?:\.\d\d)?", s or "")
    v = HX._num(m.group(1)) if m else ""
    return v if v != "" and v >= HX.MIN_PLAUSIBLE_RENT else ""


def _clean_page(url):
    """One plain load through render_clean.js (no saved cookies, no retry). A refusal or bot check raises: never go on."""
    import os, subprocess, tempfile
    from pathlib import Path
    out = Path(tempfile.mkdtemp()) / "page.html"
    npm_root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    r = subprocess.run(["node", str(Path(__file__).resolve().parent / "render_clean.js"), url, str(out)], capture_output=True,
                       text=True, timeout=150, env={**os.environ, "NODE_PATH": npm_root})
    if not out.exists():
        raise RuntimeError((r.stderr or "no page").strip()[:200])
    return out.read_text(errors="replace")


def entrata_fp_grid(url, params):
    """Entrata ProspectPortal `/conventional/` grid: li.fp-grid-item with h4.fp-name, span.available-units, 'bd / ba', rent,
    sq ft and the plan image (United Property Management, FIU 2026-12-15). The site prints the rent after its current
    special ("From $2,048"); the standard rent is in the card's min_advertised_base_rent and goes into the availability
    note. A card without a price is a wait-list plan. Opt-in by pin; page read by render_clean.js."""
    import html as _h
    rows, seen = [], set()
    for p in re.split(r'(?=<li class="fp-grid-item)', _clean_page(url))[1:]:
        t = " ".join(_h.unescape(re.sub(r"<[^>]+>", " ", p)).replace("\xa0", " ").split())
        nm = re.search(r'class="fp-name-link"[^>]*>\s*([^<]+?)\s*<', p) or re.search(r'class="fp-name[^"]*"[^>]*>\s*([^<]+?)\s*<', p)
        bb = re.search(r"Bed / Bath\s+(Studio|\d+)\s*(?:bd)?\s*(?:/\s*([\d.]+)\s*ba)?", t, re.I)   # a studio card prints no bath count
        name = _h.unescape(nm.group(1)).strip() if nm else ""
        if not name or not bb or name in seen:
            continue
        seen.add(name)
        pr = re.search(r'class="fee-transparency-text"[^>]*>([\s\S]{0,500}?)/month', p)
        m = re.search(r"\$\s?([\d,]{3,6})", pr.group(1)) if pr else None
        rent = float(m.group(1).replace(",", "")) if m else ""
        std = re.search(r"min_advertised_base_rent=(\d+)", p)
        av = re.search(r'class="available-units"[^>]*>\s*([^<]+?)\s*<', p)
        term = re.search(r"\b(\d+mo) lease", t)
        sq = re.search(r"Sq\. Ft\s*([\d,]+)", t)
        img = re.search(r'<img[^>]+src="(https://medialibrary[^"]+)"', p)
        note = [av.group(1) if av else "", f"{term.group(1)} lease" if term and rent != "" else "",
                f"rent after current special, standard rent ${int(std.group(1)):,}" if std and rent != "" and float(std.group(1)) > rent else ""]
        rows.append(HX._row(unit_or_floorplan_label=name, beds="0" if bb.group(1).lower() == "studio" else bb.group(1), baths=bb.group(2) or "",
                            sqft=sq.group(1).replace(",", "") if sq else "", base_rent=rent, price_basis="base" if rent != "" else "",
                            availability="; ".join(x for x in note if x), layout_image_url=re.sub(r"/fit-in/\d+x\d+/", "/", _h.unescape(img.group(1))) if img else "",
                            price_status="listed" if rent != "" else "not_publicly_listed"))
    return rows


HX.EXTRACTORS["entrata_fp_grid"] = entrata_fp_grid


def rentcafe_cards_clean(url, params):
    """RentCafe fp-container cards read with one plain browser load (Art 88, Alameda West, FIU 2026-12-15). Opt-in by pin."""
    import listing_adapters as LA
    return LA.rentcafe_cards(_clean_page(url))


HX.EXTRACTORS["rentcafe_cards_clean"] = rentcafe_cards_clean


def rentcafe_startingat_clean(url, params):
    """Floor-plan pages whose rent shows only in a browser, as "Starting at $X" beside the plan or unit (one plain clean load, no retry, opt-in by pin).
    Three layouts seen (FIU 2026-12-16): (1) plan cards "N Bed N Bath S Sq. Ft. [k Available] Starting at $X" (Gran Vista at Doral, Vista Lago at the
    Hammocks, Green House at Dadeland); (2) unit list "<Name> N Bed N Bath S Sq. Ft. Available ... Starting at $total Base rent $X" (Pura Vida
    Hialeah: the base rent is used, the total with fees goes to the note); (3) unit list "<Plan> Unit NNN N bed / N bath . S Sq. Ft. ... Starting
    at $X" (The Point at Coral Gables). A plan or unit seen twice is one row. Plan images are not read."""
    import html as _h
    t = " ".join(_h.unescape(re.sub(r"<(script|style)[^>]*>.*?</\1>|<[^>]+>", " ", _clean_page(url), flags=re.S)).replace("\xa0", " ").split())
    rows, seen = [], set()
    def add(label, beds, baths, sq, rent, note="", basis="starting at (plan)"):
        key = (label, beds, baths, sq, rent)
        if key in seen:
            return
        seen.add(key)
        rows.append(HX._row(unit_or_floorplan_label=label, beds="0" if str(beds).lower().startswith("stud") else beds, baths=baths, sqft=sq.replace(",", ""),
                            base_rent=float(str(rent).replace(",", "")), price_basis=basis, availability=note, price_status="listed"))
    for m in re.finditer(r"(?:([A-Z][\w/.\-]*(?: [\w/.\-]+){0,2}) )?(\d|Studio) Beds?(?:rooms?)? (\d(?:\.\d)?) Baths?(?:rooms?)? ([\d,]+) Sq\. Ft\. (?:Inquire for details |(\d+) Available )?Starting at \$([\d,]+)", t):
        nm, beds, baths, sq, av, rent = m.groups()
        add((nm or "").strip() or f"{beds} Bedroom / {baths} Bath", beds, baths, sq, rent, f"{av} available" if av else "")
    for m in re.finditer(r"([A-Z][A-Za-z0-9 ]{1,24}?) (\d|Studio) Beds? (\d(?:\.\d)?) Baths? ([\d,]+) Sq\. Ft\. (Available[^$]{0,40}?) Total Monthly Leasing Price Starting at \$([\d,.]+) Base rent \$([\d,]+)", t):
        nm, beds, baths, sq, av, tot, base = m.groups()
        add(nm.strip(), beds, baths, sq, base, f"{av.strip()}; total monthly leasing price with fees ${tot}", "base")
    for m in re.finditer(r"([A-Z]\w* Unit \d+) (\d) bed / (\d(?:\.\d)?) bath . ([\d,]+) Sq\. Ft\. ([^$]{0,40}?) Starting at \$([\d,]+)", t):
        nm, beds, baths, sq, av, rent = m.groups()
        add(nm, beds, baths, sq, rent, av.strip(), "starting at (unit)")
    return rows


HX.EXTRACTORS["rentcafe_startingat_clean"] = rentcafe_startingat_clean


def rentcafe_cards_auto(url, params):
    """RentCafe fp-container cards: plain HTTP first (MB Station prints "Starting at" rents there), one clean browser load when the host answers 403
    (The Atlantic Doral, Cascades at the Hammocks, Platform 3750: plans only, the clean render prints no rent). FIU wave 2, 2026-12-16. Opt-in by pin."""
    import listing_adapters as LA
    try:
        h = HX.fetch(url)
    except Exception:
        h = _clean_page(url)
    return LA.rentcafe_cards(h)


HX.EXTRACTORS["rentcafe_cards_auto"] = rentcafe_cards_auto


def sightmap_multi(url, params):
    """One community with one SightMap per phase (Solena West Miami, FIU 2026-12-16: Phase I 109309, Phase II 109310). params.api_urls = list of
    sightmap api addresses; rows are joined, the label gets params.labels[i] as a prefix when given. Opt-in by pin; run feed_name_audit.py after."""
    rows = []
    for i, a in enumerate(params["api_urls"]):
        lab = (params.get("labels") or [""] * len(params["api_urls"]))[i]
        for r in HX.sightmap(url, {"api_url": a}):
            if lab:
                r["unit_or_floorplan_label"] = f"{lab} {r['unit_or_floorplan_label']}".strip()
            rows.append(r)
    return rows


HX.EXTRACTORS["sightmap_multi"] = sightmap_multi


def entrata_fp_cards(url, params):
    import lxml.html
    h = _clean_page(url) if params.get("clean_render") else _fetch_or_render(url, "fp-")
    root = lxml.html.fromstring(h) if h.strip() else None
    out, seen = [], set()
    if root is None:
        return out
    # template 1: div.fp-card > .inner-card-container
    for card in root.xpath(f"//div[{_cls('fp-card')}][.//div[{_cls('inner-card-container')}]]"):
        name = _t(_first(card, f".//*[{_cls('fp-title')}]"))
        before = _t(_first(card, f".//*[{_cls('dynamic-text-before')}]"))
        after = _t(_first(card, f".//*[{_cls('dynamic-text-after')}]"))
        rent_txt = _t(_first(card, f".//*[{_cls('fee-transparency-text')}]"))
        avail = _t(_first(card, f".//*[{_cls('availability')}]"))
        special = _t(_first(card, f".//*[{_cls('lease-desc')}]"))
        img = _first(card, ".//img/@src") or ""
        price = _price(rent_txt)
        total = bool(re.search(r"total", rent_txt, re.I))
        key = (name, price)
        if not name or key in seen:
            continue
        seen.add(key)
        cc = HX.parse_concession(special) if special else ("", "")
        out.append(HX._row(unit_or_floorplan_label=name, beds=_beds(before), baths=_baths(before),
                           sqft=_sqft(after) or _sqft(before),
                           base_rent="" if total else price, total_price_with_mandatory_fees=price if total else "",
                           price_basis=("total" if total else "base") if price != "" else "",
                           concessions_raw=special, concessions_type=cc[0] if special else "",
                           concessions_value=cc[1] if special else "",
                           availability=" — ".join(x for x in [avail, rent_txt if price == "" else ""] if x) or "Available",
                           layout_image_url=img if img.startswith("http") else "",
                           price_status="listed" if price != "" else "not_publicly_listed"))
    if out:
        return out
    # template 2: li.fp-row list (name only in the name link; one li.fp-row-wrapper per room type)
    for row in root.xpath(f"//li[{_cls('fp-row')}][@data-floorplan-id]"):
        name = _t(_first(row, f".//*[{_cls('fp-name-link')}]")) or _t(_first(row, f".//*[{_cls('name')}]//*[{_cls('fp-col-text')}]"))
        bb = _t(_first(row, f".//*[{_cls('bed-bath')}]//*[{_cls('fp-col-text')}]"))
        sq = _t(_first(row, f".//*[{_cls('sq-feet')}]//*[{_cls('fp-col-text')}]"))
        img = _first(row, ".//img/@src") or ""
        special = _t(_first(row, f".//*[{_cls('lease-desc')}]"))
        opts = row.xpath(f".//li[{_cls('fp-row-wrapper')}]") or [row]
        for o in opts:
            opt = _t(_first(o, f".//*[{_cls('radio-label')}]")) or _t(_first(o, f".//*[{_cls('room-type')}]"))
            rent_txt = _t(_first(o, f".//*[{_cls('rent')}]"))
            price = _price(rent_txt)
            label = f"{name} ({opt})" if opt else name
            if re.search(r"room type|rent\s*\*", opt + " " + rent_txt, re.I) and price == "":
                continue            # column-header row inside the plan block
            if not name or (label, price) in seen:
                continue
            seen.add((label, price))
            sold = re.search(r"sold\s*out", _t(o), re.I)
            out.append(HX._row(unit_or_floorplan_label=label, beds=_beds(bb), baths=_baths(bb),
                               sqft=(re.search(r"[\d,]{3,6}", sq).group().replace(",", "") if re.search(r"[\d,]{3,6}", sq) else ""),
                               base_rent=price, price_basis="base" if price != "" else "",
                               concessions_raw=special,
                               availability="Sold Out" if sold else (rent_txt if price == "" else "Available"),
                               layout_image_url=img if img.startswith("http") else "",
                               price_status="listed" if price != "" else "not_publicly_listed"))
    return out


def thrive_unit_cards(url, params):
    import lxml.html
    root = lxml.html.fromstring(HX.fetch(url))
    out, seen = [], set()
    for c in root.xpath(f"//div[{_cls('unit-card')}][@data-floorplan-name]"):
        name = c.get("data-floorplan-name")
        unit = _t(_first(c, f".//*[{_cls('unit-floor')}]"))
        price = _price(_t(_first(c, f".//*[{_cls('unit-price-amount')}]")) or _t(_first(c, f".//*[{_cls('unit-price')}]")))
        key = (name, c.get("data-unit-id"))
        if key in seen:
            continue
        seen.add(key)
        img = _first(c, ".//img/@src") or ""
        promo = _t(_first(c, f".//*[{_cls('unit-specials')}]"))
        out.append(HX._row(unit_or_floorplan_label=name, beds=c.get("data-bed-count") or "",
                           baths=_baths(_t(_first(c, f".//*[{_cls('unit-baths')}]"))),
                           sqft=_sqft(_t(_first(c, f".//*[{_cls('unit-sqft')}]"))),
                           base_rent=price, price_basis="base" if price != "" else "",
                           concessions_raw=promo,
                           availability=" — ".join(x for x in [_t(_first(c, f".//*[{_cls('unit-availability')}]")), unit] if x),
                           layout_image_url=img, price_status="listed" if price != "" else "not_publicly_listed"))
    return out


def rentpress_json(url, params):
    h = HX.fetch(url)
    m = re.search(r"data-floorplans='([^']*)'", h)
    if not m:
        return []
    want = (params.get("property_name") or "").strip().lower()
    out = []
    for f in json.loads(_html.unescape(m.group(1))):
        if want and (f.get("floorplan_parent_property_name") or "").strip().lower() != want:
            continue
        n_av = int(f.get("floorplan_units_available") or 0)
        best = HX._num(f.get("floorplan_rent_best")) if n_av else ""
        ok = best != "" and best >= HX.MIN_PLAUSIBLE_RENT
        out.append(HX._row(unit_or_floorplan_label=f.get("floorplan_name") or "", beds=f.get("floorplan_bedrooms") or "",
                           baths=f.get("floorplan_bathrooms") or "", sqft=f.get("floorplan_sqft_min") or "",
                           base_rent=best if ok else "", price_basis="base" if ok else "",
                           concessions_raw=f.get("floorplan_specials_message") or "",
                           availability=f"{n_av} available" if n_av else "Join Waitlist (no units available)",
                           layout_image_url=f.get("floorplan_image") or "",
                           price_status="listed" if ok else "not_publicly_listed"))
    return out


G5_QUERY = ("query ApartmentComplex($locationUrn: String!, $moveInDate: String!) { apartmentComplex(locationUrn: $locationUrn) "
            "{ id floorplans(moveInDate: $moveInDate) { id name beds baths sqft rateDisplay startingRate totalAvailableUnits imageUrl } } }")


def g5_graphql_floorplans(url, params):
    import urllib.request
    body = json.dumps({"operationName": "ApartmentComplex", "query": G5_QUERY,
                       "variables": {"locationUrn": params["location_urn"], "moveInDate": ""}}).encode()
    req = urllib.request.Request("https://inventory.g5marketingcloud.com/graphql", data=body, method="POST",
                                 headers={"User-Agent": HX.UA, "Content-Type": "application/json", "Referer": url})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.loads(r.read().decode("utf-8", "replace"))
    out = []
    for f in ((d.get("data") or {}).get("apartmentComplex") or {}).get("floorplans") or []:
        p = HX._num(f.get("startingRate"))
        ok = p != "" and p >= HX.MIN_PLAUSIBLE_RENT
        n = f.get("totalAvailableUnits") or 0
        out.append(HX._row(unit_or_floorplan_label=f.get("name") or "", beds=str(f.get("beds", "")),
                           baths=str(HX._num(f.get("baths"))).replace(".0", "") if f.get("baths") else "",
                           sqft=str(f.get("sqft") or ""), base_rent=p if ok else "", price_basis="base" if ok else "",
                           availability=(f"{f.get('rateDisplay')}; {n} available" if ok else "no units available"),
                           layout_image_url=f.get("imageUrl") or "", price_status="listed" if ok else "not_publicly_listed"))
    return out


def data_plan_cards(url, params):
    import lxml.html
    root = lxml.html.fromstring(HX.fetch(url))
    out, seen = [], set()
    for li in root.xpath("//*[@data-plan-id][@data-price]"):
        name = _t(_first(li, ".//*[@data-plan-name]")) or li.get("data-plan-id")
        if name in seen:
            continue
        seen.add(name)
        beds = _t(_first(li, ".//*[@data-spec='beds']"))
        baths = _t(_first(li, ".//*[@data-spec='baths']"))
        p = HX._num(li.get("data-price"))
        ok = p != "" and p >= HX.MIN_PLAUSIBLE_RENT
        img = _first(li, ".//img/@src") or ""
        out.append(HX._row(unit_or_floorplan_label=name, beds=_beds(beds) or ("0" if "studio" in beds.lower() else ""),
                           baths=_baths(baths), base_rent=p if ok else "", price_basis="base" if ok else "",
                           availability=" — ".join(x for x in [li.get("data-status") or "", li.get("data-terms") or ""] if x),
                           layout_image_url=img if img.startswith("http") else "",
                           price_status="listed" if ok else "not_publicly_listed"))
    return out


def rentcafe_fp_detail(url, params):
    import lxml.html
    out, seen = [], set()
    for u in [url] + list(params.get("extra_urls") or []):
        h = _fetch_or_render(u, "FP_Detail_")
        if not h.strip():
            continue
        root = lxml.html.fromstring(h)
        for pane in root.xpath("//div[starts-with(@id,'FP_Detail_')]"):
            name = _t(_first(pane, ".//*[@data-selenium-id='FloorPlanName']"))
            get = lambda k: _t(_first(pane, f".//*[starts-with(@data-selenium-id,'{k}_')]"))
            price = _price(get("Rent"))
            key = (name, get("Sqft"), price)
            if not name or key in seen:
                continue
            seen.add(key)
            img = _first(pane, ".//img/@src") or _first(pane, ".//img/@data-src") or ""
            bd = get("Bed")
            out.append(HX._row(unit_or_floorplan_label=name, beds="0" if re.search(r"studio", bd, re.I) else bd,
                               baths=get("Bath"),
                               sqft=re.sub(r"[^\d]", "", get("Sqft")), base_rent=price,
                               price_basis="base" if price != "" else "",
                               availability=_t(_first(pane, ".//*[@data-selenium-id='FloorPlanAvailability']")).strip("() "),
                               layout_image_url=img if img.startswith("http") else "",
                               price_status="listed" if price != "" else "not_publicly_listed"))
    return out


def jsonld_floorplan_offers(url, params):
    h = HX.fetch(url)
    out, seen = [], set()

    def walk(x):
        if isinstance(x, dict):
            if x.get("@type") == "FloorPlan" and x.get("name"):
                yield x
            for v in x.values():
                yield from walk(v)
        elif isinstance(x, list):
            for v in x:
                yield from walk(v)
    for m in re.finditer(r"<script[^>]*application/ld\+json[^>]*>([\s\S]*?)</script>", h, re.I):
        try:
            d = json.loads(m.group(1))
        except Exception:
            continue
        for fp in walk(d):
            off = fp.get("offers") or {}
            off = off[0] if isinstance(off, list) and off else off
            p = HX._num(off.get("price")) if isinstance(off, dict) else ""
            ok = p != "" and p >= HX.MIN_PLAUSIBLE_RENT
            size = fp.get("floorSize") or {}
            size = size.get("value") if isinstance(size, dict) else size
            n = fp.get("numberOfAvailableAccommodationUnits") or {}
            n = n.get("value", n.get("minValue")) if isinstance(n, dict) else n
            if fp["name"] in seen:
                continue
            seen.add(fp["name"])
            img = fp.get("image") or ""
            img = img[0] if isinstance(img, list) and img else img
            out.append(HX._row(unit_or_floorplan_label=fp["name"], beds=str(fp.get("numberOfBedrooms", "")),
                               baths=str(fp.get("numberOfBathroomsTotal", "")),
                               sqft=str(int(size)) if isinstance(size, (int, float)) else str(size or ""),
                               base_rent=p if ok else "", price_basis="base" if ok else "",
                               availability=(f"starting at; {n} available" if ok and n else
                                             "starting at" if ok else "no units available"),
                               layout_image_url=img if isinstance(img, str) else "",
                               price_status="listed" if ok else "not_publicly_listed"))
    return out


def name_stack_cards(url, params):
    from webtext import to_text
    lines = [l.strip() for l in to_text(HX.fetch(url) or "").split("\n") if l.strip()]
    BED = re.compile(r"^(studio|\d)\s*bed(?:room)?s?$", re.I)
    BATH = re.compile(r"^(\d(?:\.\d)?)\s*bath(?:room)?s?$", re.I)
    out, seen = [], set()
    for i in range(1, len(lines) - 1):
        m = BED.match(lines[i])
        if not m or not BATH.match(lines[i + 1]):
            continue
        name = lines[i - 1]
        if not name or len(name) > 40 or name in seen or BED.match(name) or name.isupper() and len(name) > 12:
            continue
        seen.add(name)
        sqft = price = ""
        for w in lines[i + 2:i + 5]:
            sqft = sqft or _sqft(w)
            if not price and re.match(r"^\$\s?[\d,]{3,6}", w):
                price = _price(w)
        out.append(HX._row(unit_or_floorplan_label=name, beds="0" if m.group(1).lower() == "studio" else m.group(1),
                           baths=BATH.match(lines[i + 1]).group(1), sqft=sqft, base_rent=price,
                           price_basis="base" if price != "" else "",
                           availability="" if price != "" else "plan listed with no price",
                           price_status="listed" if price != "" else "not_publicly_listed"))
    return out if len(out) <= 40 else []


def rentpress_embed(url, params):
    """RentPress data embedded HTML-entity-escaped in a WordPress property page (Wood Companies, woodcompanies.com/
    <slug>/, Ohio State 2026-12-14): a "units":[...] array with unit_type ("Diplomat - 310"), unit_bedrooms,
    unit_bathrooms, unit_sqft, unit_rent_effective / unit_rent_market, unit_available_on. One row per unit, whole-unit
    rent. params.unit_type_prefix (optional) keeps only units whose unit_type starts with it."""
    h = _html.unescape(HX.fetch(url))
    units, seen, dec = [], set(), json.JSONDecoder()
    for m in re.finditer(r'"units":\[', h):          # one array per floorplan / property block: union by unit_code
        try:
            arr, _ = dec.raw_decode(h, m.end() - 1)
        except ValueError:
            continue
        for u in arr if isinstance(arr, list) else []:
            k = u.get("unit_code") or u.get("unit_type")
            if isinstance(u, dict) and k not in seen:
                seen.add(k)
                units.append(u)
    want = (params.get("unit_type_prefix") or "").strip().lower()
    out = []
    for u in units:
        label = (u.get("unit_type") or u.get("unit_name") or "").strip()
        if want and not label.lower().startswith(want):
            continue
        rent = HX._num(u.get("unit_rent_effective") or u.get("unit_rent_market") or u.get("unit_rent_best"))
        ok = rent != "" and rent >= HX.MIN_PLAUSIBLE_RENT
        avail = u.get("unit_available_on") or ""
        out.append(HX._row(unit_or_floorplan_label=label, beds=str(u.get("unit_bedrooms") or ""),
                           baths=str(u.get("unit_bathrooms") or ""), sqft=str(u.get("unit_sqft") or ""),
                           base_rent=rent if ok else "", price_basis="base" if ok else "",
                           concessions_raw=u.get("unit_specials_message") or "",
                           availability=(f"available {avail}" if avail else ("available" if u.get("unit_available") == "1" else "")),
                           price_status="listed" if ok else "not_publicly_listed"))
    return out


for _f in (entrata_fp_cards, thrive_unit_cards, rentpress_json, g5_graphql_floorplans, data_plan_cards,
           rentcafe_fp_detail, jsonld_floorplan_offers, name_stack_cards, rentpress_embed):
    HX.EXTRACTORS.setdefault(_f.__name__, _f)


# ---------------------------------------------------------------------------------------------------------------------
# Second-pass priced sources (ASU / UCF / Ohio State, 2026-12-14). New backend names only, opt-in by config; detect()
# never proposes them. Price labels use the legacy row fields: price_basis says what the number is
#   base              the plan's (or unit's) own advertised rent, as every other adapter writes it
#   advertised_range  a stated range for a bed type or the whole property ("Rent Range $1395 - $1650"); price_max is
#                     carried in availability as "advertised range $lo-$hi" (convert() reads it)
#   advertised_from   a stated "from / starting at / as low as" figure for a bed type or the property
#   listed_unit       one unit listed by a realtor or manager; the price is for that unit only
#   per_semester      a university rate per person per semester, not converted to a month
# A realtor / manager page whose units come and go returns one "(no active listings)" placeholder when it loads fine
# but lists nothing (kept by listing_post.keep_row: label starts with "(" and price_status not_publicly_listed).
# ---------------------------------------------------------------------------------------------------------------------
import os as _os
import subprocess as _sp
import tempfile as _tf


def _no_listings(note):
    return HX._row(unit_or_floorplan_label="(no active listings)", availability=note, price_status="not_publicly_listed")


def _bed_norm(s):
    s = (s or "").strip()
    w = re.match(r"(?i)(one|two|three|four|five)\b", s)
    if w:
        return str(["one", "two", "three", "four", "five"].index(w.group(1).lower()) + 1)
    if re.fullmatch(r"(?i)studio|efficiency|0", s):
        return "0"
    m = re.match(r"(\d+)(?:\s*(?:bed|bd|br|bedroom)s?\b.*)?$", s, re.I)
    return m.group(1) if m else ""


def _num_or_blank(s):
    v = HX._num(s) if s not in (None, "") else ""
    return v if v != "" and v >= HX.MIN_PLAUSIBLE_RENT else ""


def _fetch_bytes(url, timeout=60):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": HX.UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _pdf_ocr_text(url, first=None, last=None):
    """Text of a PDF that has no text layer: pdftoppm (200 dpi) + tesseract, both Homebrew binaries on this Mac.
    Returns "" when either tool is missing, so the caller's fallback runs."""
    import shutil
    if not (shutil.which("pdftoppm") and shutil.which("tesseract")):
        return ""
    d = _tf.mkdtemp()
    pdf = _os.path.join(d, "f.pdf")
    open(pdf, "wb").write(_fetch_bytes(url))
    cmd = ["pdftoppm", "-r", "200", "-png"] + (["-f", str(first)] if first else []) + (["-l", str(last)] if last else [])
    _sp.run(cmd + [pdf, _os.path.join(d, "pg")], capture_output=True, timeout=120)
    out = []
    for f in sorted(x for x in _os.listdir(d) if x.endswith(".png")):
        r = _sp.run(["tesseract", _os.path.join(d, f), "-"], capture_output=True, text=True, timeout=120)
        out.append(r.stdout)
    return "\n".join(out)


def _pdf_decode_lit(s):
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c != "\\":
            out.append(c)
            i += 1
            continue
        i += 1
        if i >= len(s):
            break
        n = s[i]
        if n in "nrtbf":
            out.append({"n": "\n", "r": "\r", "t": "\t", "b": "\b", "f": "\f"}[n])
            i += 1
        elif n in "()\\":
            out.append(n)
            i += 1
        elif n.isdigit():
            octs = n
            i += 1
            for _ in range(2):
                if i < len(s) and s[i].isdigit():
                    octs += s[i]
                    i += 1
                else:
                    break
            out.append(chr(int(octs, 8)))
        else:
            out.append(n)
            i += 1
    return "".join(out)


def _pdf_text_layer(data):
    """Text of a PDF's text layer with no poppler binary. Content streams are FlateDecode (or already plain).
    Glyphs in one TJ array are concatenated; runs on the same baseline are one line. Returns "" when the file
    has no text operators (a scanned page), so the caller can still OCR."""
    import zlib
    lit = re.compile(r"\((?:\\.|[^\\)])*\)")

    def strings_in(blob):
        return [_pdf_decode_lit(m.group(0)[1:-1]) for m in lit.finditer(blob)]

    items = []
    for m in re.finditer(rb"stream\r?\n", data):
        start = m.end()
        end = data.find(b"endstream", start)
        if end < 0:
            continue
        raw = data[start:end]
        if raw.endswith(b"\r\n"):
            raw = raw[:-2]
        elif raw.endswith(b"\n"):
            raw = raw[:-1]
        try:
            dec = zlib.decompress(raw)
        except Exception:
            dec = raw if (b"Tj" in raw or b"TJ" in raw) else b""
        if b"Tj" not in dec and b"TJ" not in dec:
            continue
        text = dec.decode("latin1", "replace")
        x = y = 0.0
        for op in re.finditer(
                r"([0-9.\-]+)\s+([0-9.\-]+)\s+([0-9.\-]+)\s+([0-9.\-]+)\s+([0-9.\-]+)\s+([0-9.\-]+)\s+Tm"
                r"|\[(.*?)\]\s*TJ|\(((?:\\.|[^\\)])*)\)\s*Tj", text, re.S):
            if op.group(1) is not None:
                x, y = float(op.group(5)), float(op.group(6))
            elif op.group(7) is not None:
                items.append((y, x, "".join(strings_in(op.group(7)))))
            else:
                items.append((y, x, _pdf_decode_lit(op.group(8))))
    lines = []
    for y, x, t in items:
        if not t or not t.strip():
            continue
        placed = False
        for line in lines[-8:]:
            if abs(line[0] - y) < 1.5:
                line[1].append((x, t))
                placed = True
                break
        if not placed:
            lines.append((y, [(x, t)]))
    out = []
    for _y, parts in lines:
        parts.sort(key=lambda p: p[0])
        out.append("".join(p[1] for p in parts))
    return "\n".join(out)


def _pdf_text(url, first=None, last=None):
    """Text layer of a PDF (`pdftotext -layout` when poppler is installed, else _pdf_text_layer), OCR
    (_pdf_ocr_text) when the PDF has no text layer. A response that is not a PDF (a 404 page) raises, so a
    moved file is a failure, not an empty read. Colony Club's brochure has a text layer; pdf_ocr skipped it
    and a machine without tesseract fell through to the one-row home-page rent range (2026-12-18)."""
    import shutil
    data = _fetch_bytes(url)
    if not data.startswith(b"%PDF"):
        raise ValueError(f"not a PDF: {url}")
    text = ""
    if shutil.which("pdftotext"):
        d = _tf.mkdtemp()
        pdf = _os.path.join(d, "f.pdf")
        open(pdf, "wb").write(data)
        cmd = ["pdftotext", "-layout"] + (["-f", str(first)] if first else []) + (["-l", str(last)] if last else [])
        r = _sp.run(cmd + [pdf, "-"], capture_output=True, text=True, timeout=120)
        text = r.stdout or ""
    if not text.strip():
        text = _pdf_text_layer(data)
    if text.strip():
        return text
    return _pdf_ocr_text(url, first, last)


def _linked_pdf(page_url, rx):
    """URL of the first PDF the page links to whose link text or (URL-decoded) file name matches rx. The site's own link
    is followed each run, so a renamed file is picked up; a page with no matching link returns ""."""
    import lxml.html
    from urllib.parse import quote, unquote, urljoin
    root = lxml.html.fromstring(HX.fetch(page_url))
    for a in root.xpath("//a[@href]"):
        href = (a.get("href") or "").strip()
        if not re.search(r"\.pdf(?:$|[?#])", href, re.I):
            continue
        if re.search(rx, _t(a), re.I) or re.search(rx, unquote(href.rsplit("/", 1)[-1]), re.I):
            return quote(urljoin(page_url, href), safe=":/?&=#%")
    return ""


def _saved_html(params):
    """First existing params.html_files page. Repo-relative and Mac checkout paths resolve here.
    None when the pin lists no files, so a live fetch can still run. "" when it lists files and
    none of them are on disk: that is not a reason to open the live URL (Aviada answers 429 and
    then an "I am human" checkbox; SecureCafe answers 403). Checked-in chrome_pages captures are
    how those floor-plans pages are read (DTN, Michigan State, Aviada, 2026-12-18)."""
    from listing_post import resolve_repo_file
    files = params.get("html_files") or []
    if not files:
        return None
    for f in files:
        path = resolve_repo_file(f)
        if _os.path.exists(path):
            return open(path, errors="replace").read()
    return ""


def _fetch_html(url, insecure_tls=False):
    """GET a page. insecure_tls builds a one-request context that does not check the
    certificate. The process default context is left verifying. Used for Acacia Court,
    whose only certificate is self-signed for acaciaseattle.com and www (2026-12-18)."""
    from common import require_enabled, UA
    require_enabled(url)
    if not insecure_tls:
        return HX.fetch(url)
    import ssl
    import urllib.request
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30, context=ctx) as resp:
        return resp.read().decode("utf-8", "replace")


_EQ_RESTRICTED = re.compile(r"income|affordable|\bmfte\b", re.I)


def _equity_restricted(unit):
    """Income-restricted / MFTE Equity units. The AFFORDABLE flag alone is not enough:
    Lane's top-floor A.10 is flagged Y and its card does not say income or MFTE."""
    bits = [str(unit.get("FloorplanName") or ""), str(unit.get("Description") or "")]
    for amenity in unit.get("Amenities") or []:
        if isinstance(amenity, dict):
            bits.append(" ".join(str(amenity.get(k) or "") for k in ("Name", "DisplayName", "AmenityName", "Description")))
        else:
            bits.append(str(amenity))
    return bool(_EQ_RESTRICTED.search(" ".join(bits)))


def equity_units(url, params):
    """Equity Residential availability (ea5.unitAvailability JSON in the rendered page).

    Plain HTTP from this VM is Cloudflare 403. A checked-in chrome_pages file
    (params.html_files) is the page box Chrome already rendered with no CAPTCHA.
    When that list is set, the live URL is not requested. Income-restricted units
    are dropped. One listed_unit row per remaining available unit at BestTerm.Price."""
    html = _saved_html(params)
    if html is None:
        html = _fetch_html(url, insecure_tls=bool(params.get("insecure_tls")))
    if html == "":
        return []
    if re.search(r"just a moment|performing security verification|cf-challenge", (html or "")[:4000], re.I):
        raise RuntimeError("cloudflare challenge")
    mark = re.search(r"ea5\.unitAvailability\s*=\s*", html or "")
    if not mark:
        raise RuntimeError("no ea5.unitAvailability on the page")
    data, _ = json.JSONDecoder().raw_decode(html, mark.end())
    basis = params.get("price_basis") or "listed_unit"
    note = params.get("note") or "listed unit"
    rows, labels = [], set()
    for group in data.get("BedroomTypes") or []:
        for unit in group.get("AvailableUnits") or []:
            if _equity_restricted(unit):
                continue
            price = _num_or_blank((unit.get("BestTerm") or {}).get("Price"))
            beds = "" if unit.get("Bed") is None else str(unit.get("Bed"))
            baths = "" if unit.get("Bath") is None else str(unit.get("Bath"))
            if baths.endswith(".0"):
                baths = baths[:-2]
            sqft = str(unit.get("SqFt") or "").replace(",", "")
            floor_m = re.search(r"(\d+)", str(unit.get("Floor") or ""))
            floor = floor_m.group(1) if floor_m else str(unit.get("Floor") or "")
            date = str(unit.get("AvailableDate") or "")
            label = f"{beds} bed, {sqft} sq ft, floor {floor}, {date}".strip(" ,")
            if not label:
                continue
            if label in labels:
                label = f"{label}, unit {unit.get('UnitId')}"
            labels.add(label)
            img = str(unit.get("Floorplan") or unit.get("UNITFLOORPLAN") or "").strip()
            if not img.startswith("http"):
                photos = unit.get("Photos") or []
                if photos and isinstance(photos[0], dict):
                    img = str(photos[0].get("ImageUrl") or "").strip()
            rows.append(HX._row(
                unit_or_floorplan_label=label, beds=beds, baths=baths, sqft=sqft, base_rent=price,
                price_basis=basis if price != "" else "",
                availability=note if price != "" else "plan listed with no price",
                layout_image_url=img if img.startswith("http") else "",
                price_status="listed" if price != "" else "not_publicly_listed"))
    return rows


HX.EXTRACTORS["equity_units"] = equity_units


def _page_text(u, params):
    from webtext import to_text
    mode = params.get("fetch") or "http"
    if mode == "pdf_ocr":
        return _pdf_ocr_text(u, params.get("pdf_first_page"), params.get("pdf_last_page")), ""
    if mode == "pdf_text":         # third pass 2026-12-14: PDF with a text layer (OCR only when it has none)
        return " ".join(_pdf_text(u, params.get("pdf_first_page"), params.get("pdf_last_page")).split()), ""
    saved = _saved_html(params)
    if saved is not None:
        h = saved
    elif mode == "render":
        import listing_adapters as LA
        h = LA._rendered(u, params.get("render_selector") or None, int(params.get("render_wait_ms") or 0))
    elif mode == "clean":          # one plain load through render_clean.js (no saved cookies); a refusal or bot check raises (FIU 2026-12-16)
        h = _clean_page(u)
    elif mode == "auto":           # plain HTTP, the rendered page when the fetch fails (403) or lacks params.need
        h = _fetch_or_render(u, params.get("need") or "<")
    else:
        h = _fetch_html(u, insecure_tls=bool(params.get("insecure_tls")))
    if params.get("strip_comments"):
        # Visitors do not see <!-- -->. Hendricks and Trout Housing keep old unit tables there.
        h = re.sub(r"<!--.*?-->", " ", h or "", flags=re.S)
    t = " ".join(to_text(h or "", keep_links=bool(params.get("keep_links")), limit=400000).split())
    return t, h or ""


def _jsonld_plans(h):
    """schema.org FloorPlan objects by lower-cased name -> (beds, baths, sqft)."""
    out = {}

    def walk(x):
        if isinstance(x, dict):
            if x.get("@type") == "FloorPlan" and x.get("name"):
                size = x.get("floorSize") or {}
                size = size.get("value") if isinstance(size, dict) else size
                out[str(x["name"]).strip().lower()] = (str(x.get("numberOfBedrooms", "") or ""),
                                                       str(x.get("numberOfBathroomsTotal", "") or ""), str(size or ""))
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    for m in re.finditer(r"<script[^>]*application/ld\+json[^>]*>([\s\S]*?)</script>", h or "", re.I):
        try:
            walk(json.loads(m.group(1)))
        except Exception:
            continue
    return out


def _run_spec(spec, url):
    import listing_adapters as LA
    try:
        return HX.EXTRACTORS[spec["backend"]](spec.get("url") or url, LA._abs_params(spec.get("params"))) or []
    except Exception:
        return []


def _card_option_rows(text, params, seen):
    """One row per priced tier printed after a featured floor-plan card.

    card_head matches the plan line (`The Hoxton 5 BR • 5 BA 1566 SF Starting at $1,519` or `Sold Out`).
    card_option matches each tier between that card and the next (`The Hoxton Signature, En-Suite $1,549`,
    `The Stoneleigh 2 Bed Spaces $3,678`). Beds, baths and sqft come from the card. A card with no tier
    keeps its Starting-at price. The Starting-at figure is not also stored when tiers exist."""
    heads = list(re.finditer(params["card_head"], text))
    opt = re.compile(params["card_option"]) if params.get("card_option") else None
    out = []
    for i, c in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else c.end() + int(params.get("card_span") or 2500)
        span = text[c.start():end]
        g = {k: (v or "").strip() for k, v in c.groupdict().items()}
        name = g.get("name") or ""
        sold = bool(re.search(r"sold out", g.get("status") or "", re.I))
        tiers = []
        if opt:
            for m in opt.finditer(span):
                og = {k: (v or "").strip() for k, v in m.groupdict().items()}
                if og.get("name") and og["name"] != name:
                    continue
                tiers.append(og)
        items = tiers or ([{"option": "", "price": g.get("price")}] if g.get("price") else [])
        for og in items:
            option = og.get("option") or ""
            label = f"{name} ({option})" if option else name
            lo = _num_or_blank(og.get("price"))
            key = (label, lo, "")
            if not label or key in seen:
                continue
            seen.add(key)
            note = params.get("note") or ""
            head = ("card says Sold Out; price is printed in the plan table" if sold and lo != ""
                    else ("price as printed on the page" if lo != "" else "plan listed with no price"))
            out.append(HX._row(unit_or_floorplan_label=label, beds=_bed_norm(g.get("beds") or ""),
                                baths=g.get("baths") or "", sqft=(g.get("sqft") or "").replace(",", ""),
                                base_rent=lo, price_basis="base" if lo != "" else "",
                                availability="; ".join(x for x in [head, note] if x),
                                price_status="listed" if lo != "" else "not_publicly_listed"))
    return out


def text_rows(url, params):
    """Configurable page-text reader for small sites that print prices as prose or simple cards (second-pass sources,
    2026-12-14). Like text_regex (same pattern spec: regex with named groups name / beds / baths / sqft / price /
    price_hi / concession, run over the page text with whitespace collapsed), plus what those sources needed:
      params.fetch        "http" (default), "render" (shared browser), "auto" (HTTP, rendered page on 403 or when
                          params.need is missing) or "pdf_ocr" (pdftoppm + tesseract on a PDF with no text layer)
      params.html_files   checked-in HTML (data/<campus>/chrome_pages/<slug>.html). The live URL is not
                          fetched, including when every listed path is missing. RentCafe SecureCafe floor
                          plans 403 a plain request, and Aviada 429s into an "I am human" checkbox
                          (DTN and Aviada, 2026-12-18)
      params.keep_links   keep markdown links in the text, so a pattern can anchor on a card's href
      params.urls         several pages (one plan per page); params.section = [start, end] cuts the text
      pattern.label       format string over the groups ("{name} — Upgrade"); pattern.beds/baths/name fill blanks
      price_basis         per pattern or params: base (default), advertised_range / advertised_from (a range or
                          "from" figure for a bed type or the property), listed_unit
      note                appended to availability ("per bed space", "Zendoor manager page", ...)
      params.jsonld_merge fill beds / baths / sqft from the page's schema.org FloorPlan objects by plan name
      params.prefer       {backend, url, params}: if it returns priced rows, those are returned instead (a unit feed
                          that is empty most of the year, with the stated range as the fallback)
      params.fallback     {backend, url, params}: run when the patterns match nothing (a PDF that fails to OCR)
      params.empty_label  when nothing matches on a page that loaded: one "(no active listings)" row with this note
      params.pdf_link     (third pass 2026-12-14) regex on link text / file name: `url` is the site's page, and the PDF
                          it links to is read instead (with fetch "pdf_text" or "pdf_ocr"); no such link raises
      params.delay_s      seconds between requests to this host inside one run (a Duda site reset every connection for hours after
                          a run of quick reads, Penn State 2026-12-15)
      params.strip_comments  drop <!-- --> before the text is matched. webtext.to_text keeps those comments, and
                          Hendricks / Trout Housing leave old rents there (Penn State 2026-12-18). Off by default.
      params.card_head / card_option  a featured-card page (Sweetwater homepage, 2026-12-18): card_head names the plan
                          and its beds/baths/sqft; card_option is each priced tier printed after that card and before
                          the next one. The card's "Starting at" line is not a second row.
      pattern.image       floor-plan image URL for that pattern's rows (Lenox bedroom pages).
    fetch "pdf_text" (third pass 2026-12-14): the PDF's text layer (pdftotext -layout), OCR when it has none.
    Rows dedupe on (label, price, price_hi)."""
    if params.get("prefer"):
        pre = _run_spec(params["prefer"], url)
        if any(_num_or_blank(r.get("base_rent")) != "" for r in pre):
            return pre
    if params.get("pdf_link"):
        from urllib.parse import unquote as _unquote
        pdf = _linked_pdf(url, params["pdf_link"])
        if not pdf:
            raise RuntimeError(f"pdf_link: no PDF link matching {params['pdf_link']!r} on {url}")
        params = dict(params, urls=[pdf],
                      note="; ".join(x for x in [params.get("note"), f"read from {_unquote(pdf.rsplit('/', 1)[-1])}"] if x))
    rows, seen, loaded = [], set(), False
    for u in params.get("urls") or [url]:
        if params.get("delay_s"):
            _polite_wait(u, params["delay_s"])
        try:
            t, h = _page_text(u, params)
        except Exception:
            continue
        loaded = loaded or bool(t.strip())
        sec = params.get("section")
        if sec:
            i = t.find(sec[0])
            if i < 0:
                continue
            j = t.find(sec[1], i + len(sec[0])) if len(sec) > 1 and sec[1] else -1
            t = t[i:j] if j > 0 else t[i:]
        if params.get("card_head"):
            got = _card_option_rows(t, params, seen)
            rows.extend(got)
            if got:
                continue
        ld = _jsonld_plans(h) if params.get("jsonld_merge") else {}
        for p in params.get("patterns") or []:
            for m in re.finditer(p["pattern"], t, re.I):
                g = {k: (v or "").strip() for k, v in m.groupdict().items()}
                name = g.get("name") or p.get("name") or ""
                fmt = dict(g, name=name)
                label = p["label"].format(**fmt) if p.get("label") else name
                beds = _bed_norm(g.get("beds") or str(p.get("beds", "")) or (name if re.match(r"(?i)(one|two|three|four|five|studio)\b|\d\s*bed", name) else ""))
                baths = g.get("baths") or str(p.get("baths", ""))
                sqft = (g.get("sqft") or "").replace(",", "")
                if ld and name.lower() in ld:
                    b2, ba2, sq2 = ld[name.lower()]
                    beds, baths, sqft = beds or b2, baths or ba2, sqft or sq2
                lo, hi = _num_or_blank(g.get("price")), _num_or_blank(g.get("price_hi"))
                rng = lo != "" and hi != "" and hi > lo
                basis = p.get("price_basis") or params.get("price_basis") or "base"
                if basis == "advertised_range" and not rng and lo != "":
                    basis = "advertised_from"
                note = "; ".join(x for x in [p.get("note"), params.get("note")] if x)
                if basis == "advertised_range" or rng:
                    head = f"advertised range ${int(lo)}-${int(hi)}"
                elif basis == "advertised_from":
                    head = f"advertised from ${int(lo)}"
                else:
                    head = ("" if note else "price as printed on the page") if lo != "" else "plan listed with no price"
                key = (label, lo, hi)
                if not label or key in seen:
                    continue
                seen.add(key)
                promo = g.get("concession") or ""
                cc = HX.parse_concession(promo) if promo else ("", "")
                rows.append(HX._row(unit_or_floorplan_label=label, beds=beds, baths=baths, sqft=sqft, base_rent=lo,
                                    price_basis=basis if lo != "" else "",
                                    concessions_raw=promo, concessions_type=cc[0], concessions_value=cc[1],
                                    availability="; ".join(x for x in [head, note] if x),
                                    layout_image_url=p.get("image") or "",
                                    price_status="listed" if lo != "" else "not_publicly_listed"))
    if not rows and params.get("fallback"):
        rows = _run_spec(params["fallback"], url)
    if not rows and loaded and params.get("empty_label"):
        rows = [_no_listings(params["empty_label"])]
    return rows


def sierra_idx_listings(url, params):
    """Sierra Interactive IDX search page of a local brokerage (kennethjamesrealty.com/<building>-for-rent/,
    Tempe condos, ASU 2026-12-14): div.si-listing cards with the rent in data-price, address in
    .si-listing__title-main, Beds / Baths / Sq.Ft. info values, MLS number, and a photo label ("Sold on 11/1/2026",
    "Leased") on listings that are no longer available (skipped). One row per listed unit, price_basis listed_unit.
    params.address_match: street prefixes to keep (the saved search is by subdivision; a stray listing elsewhere
    is dropped). No current listing -> one "(no active listings)" row."""
    import lxml.html
    h = HX.fetch(url)
    root = lxml.html.fromstring(h)
    match = [" ".join(m.lower().split()) for m in params.get("address_match") or []]
    rows, seen = [], set()
    for c in root.xpath(f"//div[{_cls('si-listing')}][@data-url]"):
        addr = _t(_first(c, f".//*[{_cls('si-listing__title-main')}]"))
        if not addr or addr in seen:
            continue
        seen.add(addr)
        if match and not any(" ".join(addr.lower().split()).startswith(m) for m in match):
            continue
        status = _t(_first(c, f".//*[{_cls('si-listing__photo-label')}]"))
        if re.search(r"sold|leased|rented|closed|off market|expired|withdrawn", status, re.I):
            continue
        info = {}
        for d in c.xpath(f".//*[{_cls('si-listing__info')}]/div"):
            info[_t(_first(d, f".//*[{_cls('si-listing__info-label')}]")).lower()] = _t(_first(d, f".//*[{_cls('si-listing__info-value')}]"))
        price = _num_or_blank(_first(c, ".//@data-price") or _price(_t(_first(c, f".//*[{_cls('si-listing__photo-price')}]"))))
        mls = re.search(r"#:\s*(\w+)", _t(_first(c, f".//*[{_cls('si-listing__footer')}]")))
        rows.append(HX._row(unit_or_floorplan_label=addr, beds=_bed_norm(info.get("beds", "")), baths=info.get("baths", ""),
                            sqft=info.get("sq.ft.", "").replace(",", ""), base_rent=price,
                            price_basis="listed_unit" if price != "" else "",
                            availability="; ".join(x for x in ["listed unit (price for this unit only)",
                                                                f"MLS {mls.group(1)}" if mls else "", status] if x),
                            price_status="listed" if price != "" else "not_publicly_listed"))
    if not rows and re.search(r"si-listings|Properties", h or ""):
        rows = [_no_listings("realtor page loaded; no unit of this building is listed for rent today")]
    return rows


def weichert_listings(url, params):
    """Weichert brokerage neighborhood page (weichert.com/<ST>/<County>/<City>/<Hood>/for-rent/, ASU 2026-12-14):
    each card is section.listingSummaryDisplay with a data-listing JSON (addr, price, beds "2 beds", bathsshort
    "2.0 baths", sqft, saletype, mls). One row per listed unit; params.address_match keeps one building's street
    address (the hood page can list neighbours). No current listing -> one "(no active listings)" row."""
    h = HX.fetch(url)
    match = [" ".join(m.lower().split()) for m in params.get("address_match") or []]
    rows, seen = [], set()
    for m in re.finditer(r"data-listing='([^']*)'", h or ""):
        try:
            d = json.loads(_html.unescape(m.group(1)))
        except ValueError:
            continue
        addr = " ".join((d.get("addr") or "").split())
        if not addr or d.get("mls") in seen or "rent" not in (d.get("saletype") or "rent").lower():
            continue
        seen.add(d.get("mls"))
        if match and not any(addr.lower().startswith(x) for x in match):
            continue
        price = _num_or_blank(d.get("price"))
        bm = re.match(r"(\d+(?:\.\d)?)", d.get("bathsshort") or d.get("baths") or "")
        rows.append(HX._row(unit_or_floorplan_label=addr, beds=_bed_norm(re.sub(r"\s*beds?$", "", d.get("beds") or "", flags=re.I)),
                            baths=(bm.group(1).replace(".0", "") if bm else ""), sqft=str(d.get("sqft") or ""),
                            base_rent=price, price_basis="listed_unit" if price != "" else "",
                            availability=f"listed unit (price for this unit only); MLS {d.get('mls')}",
                            price_status="listed" if price != "" else "not_publicly_listed"))
    if not rows and "listings" in (h or ""):
        rows = [_no_listings("realtor page loaded; no unit of this building is listed for rent today")]
    return rows


def realtor_unit_pages(url, params):
    """Single-unit listing pages of local brokerages (floridahomegrouprealty.com/en/mls-properties/property/<slug>/
    "Listed price: $1,295/mo. MLS status: active."; houseswithhart.net IDX "5 Beds 3.5 Baths 1,604 sqft $2,650/month
    ... Overview Active"; UCF 2026-12-14). params.urls: [{url, label}] (default: the config url). A page that is gone
    (404) or whose status is no longer active is skipped; when no page has an active listing the result is one
    "(no active listings)" row, so a leased unit does not read as a scrape failure. Add a newly listed unit's page to
    params.urls by hand."""
    import urllib.error
    from webtext import to_text
    pages = params.get("urls") or [{"url": url}]
    rows, gone = [], []
    for pg in pages:
        u = pg["url"] if isinstance(pg, dict) else pg
        try:
            h = HX.fetch(u)
        except urllib.error.HTTPError as e:
            gone.append(f"{e.code}")
            continue
        t = " ".join(to_text(h or "", keep_links=False, limit=200000).split())
        st = re.search(r"MLS status:\s*([A-Za-z ]+?)\.", t) or re.search(r"\bOverview\s+(Active|Pending|Closed|Expired|Withdrawn|Leased|Rented|Sold|Coming Soon)\b", t)
        status = st.group(1).strip().lower() if st else ""
        pm = re.search(r"Listed price:\s*\$\s?([\d,]+)\s*/\s*mo", t) or re.search(r"\$\s?([\d,]+)\s*/\s*month", t)
        if not pm or (status and status not in ("active", "coming soon")):
            gone.append(status or "no price")
            continue
        price = _num_or_blank(pm.group(1))
        bm = re.search(r"\b(\d+)\s*beds?\b", t, re.I)
        bam = re.search(r"\b(\d+(?:\.\d)?)\s*baths?\b", t, re.I)
        sm = re.search(r"\b([\d,]{3,6})\s*sq\.?\s*ft\b", t, re.I)
        mls = re.search(r"MLS\s*#\s*:?\s*([A-Z]?\d{5,})", t)
        label = (pg.get("label") if isinstance(pg, dict) else "") or u.rstrip("/").rsplit("/", 1)[-1]
        rows.append(HX._row(unit_or_floorplan_label=label, beds=bm.group(1) if bm else "", baths=bam.group(1) if bam else "",
                            sqft=sm.group(1).replace(",", "") if sm else "", base_rent=price,
                            price_basis="listed_unit" if price != "" else "",
                            availability="; ".join(x for x in ["listed unit (price for this unit only)",
                                                                f"MLS {mls.group(1)}" if mls else "",
                                                                f"status {status}" if status else ""] if x),
                            price_status="listed" if price != "" else "not_publicly_listed"))
    if not rows:
        rows = [_no_listings("realtor unit page(s) no longer active (" + ", ".join(gone) + "); no unit listed today")]
    return rows


def udr_floorplans(url, params):
    """UDR community floor-plans page (udr.com/<city>-apartments/<area>/<community>/floor-plans/, UCF 2026-12-14):
    inline "floorPlans":[{Name, bedRooms, bathRooms, sqFtMin, rentMin, units:[{marketingName, lowestRent:{baseRent,
    leaseTerm}, AvailableDateLabel}]}] in the page (plain HTTP 200). One row per available unit at its lowest rent
    over the lease terms shown (a unit is listed once per term); a plan with no unit gets one row at its rentMin."""
    h = HX.fetch(url)
    dec = json.JSONDecoder()
    m = re.search(r'"floorPlans":\[', h or "")
    if not m:
        return []
    plans, _ = dec.raw_decode(h, m.end() - 1)
    rows = []
    for f in plans:
        img = ((f.get("listingImage") or {}).get("src")) or ""
        base = dict(beds=str(f.get("bedRooms", "")), baths=str(f.get("bathRooms", "")).replace(".00", "").replace(".0", ""),
                    sqft=str(f.get("sqFtMin") or ""), layout_image_url=img if img.startswith("http") else "")
        best = {}
        for u in f.get("units") or []:
            lr = u.get("lowestRent") or {}
            r = _num_or_blank(lr.get("baseRent") or u.get("rent"))
            k = u.get("marketingName") or u.get("lookUpName")
            if r != "" and (k not in best or r < best[k][0]):
                best[k] = (r, lr.get("leaseTerm"), u.get("AvailableDateLabel") or "", u.get("sqFt"))
        for k, (r, term, av, sq) in best.items():
            rows.append(HX._row(unit_or_floorplan_label=f"{f.get('Name')} — #{k}", **dict(base, sqft=str(sq or base["sqft"])),
                                base_rent=r, price_basis="base",
                                availability="; ".join(x for x in [f"available {av}" if av else "",
                                                                    f"lowest of the lease terms shown ({term}-month)" if term else ""] if x),
                                price_status="listed"))
        if not best:
            r = _num_or_blank(f.get("rentMin"))
            rows.append(HX._row(unit_or_floorplan_label=f.get("Name") or "", **base, base_rent=r,
                                price_basis="base" if r != "" else "",
                                availability="rent starting at (plan, no unit listed)" if r != "" else "no units available",
                                price_status="listed" if r != "" else "not_publicly_listed"))
    return rows


def resman_portal(url, params):
    """ResMan applicant portal availability page (<x>.myresman.com/Portal/Applicants/Availability?a=&p=, UCF
    2026-12-14; server-rendered, plain HTTP 200). Plan panels div.unit-type (h4 name, Bedrooms, Bathrooms, Sq Ft,
    Rent "1,579.00 - 1,649.00" with no $ sign) and unit panels div.unit.available-unit (h4 unit number, data-unit-type,
    lease-term table with data-total-rent-value). One row per unit at its lowest term rent; a plan with no unit shown
    keeps one row with its rent range."""
    import lxml.html
    root = lxml.html.fromstring(HX.fetch(url))
    fix = lambda s: re.sub(r"\b(Ft)( Ft)+\b", r"\1", " ".join((s or "").split()))

    def fields(el):
        out = {}
        for fw in el.xpath(f".//div[{_cls('fw')}]"):
            k, v = _t(_first(fw, f"./div[{_cls('fl')}]")), _t(_first(fw, f"./div[{_cls('fv')}]"))
            if k:
                out[k.lower()] = v
        return out
    bare = lambda s: [HX._num(x) for x in re.findall(r"\d{1,3}(?:,\d{3})*\.\d\d", s or "")]
    plans = {}
    for p in root.xpath(f"//div[{_cls('unit-type')}]"):
        name = fix(_t(_first(p, ".//h4")))
        if name:
            plans[name] = (fields(p), _first(p, ".//img/@data-lazy") or "")
    units = {}
    for u in root.xpath(f"//div[{_cls('unit')}][{_cls('available-unit')}]"):
        units.setdefault(fix(u.get("data-unit-type")), []).append(u)
    rows = []
    for name, (f, img) in plans.items():
        common = dict(beds=f.get("bedrooms", ""), baths=f.get("bathrooms", "").replace(".00", "").replace(".50", ".5"),
                      sqft=f.get("sq ft", ""), layout_image_url=img if img.startswith("http") else "")
        us = units.get(name) or []
        for u in us:
            rents = [HX._num(x) for x in u.xpath(".//@data-total-rent-value")] or bare(_t(_first(u, ".//table")))
            rents = [r for r in rents if r != "" and r >= HX.MIN_PLAUSIBLE_RENT]
            av = re.search(r"Available on ([\d/]+)", _t(u))
            uf = fields(u)
            rows.append(HX._row(unit_or_floorplan_label=f"{name} — {_t(_first(u, './/h4'))}",
                                **dict(common, sqft=uf.get("sq ft") or common["sqft"]),
                                base_rent=min(rents) if rents else "", price_basis="base" if rents else "",
                                availability="; ".join(x for x in [f"available {av.group(1)}" if av else "",
                                                                    "lowest of the lease terms shown" if len(rents) > 1 else ""] if x),
                                price_status="listed" if rents else "not_publicly_listed"))
        if not us:
            rr = [r for r in bare(f.get("rent", "")) if r != "" and r >= HX.MIN_PLAUSIBLE_RENT]
            lo, hi = (min(rr), max(rr)) if rr else ("", "")
            rows.append(HX._row(unit_or_floorplan_label=name, **common, base_rent=lo, price_basis="base" if rr else "",
                                availability=(f"advertised range ${int(lo)}-${int(hi)}; plan rent, no unit shown" if rr and hi > lo
                                              else "plan rent, no unit shown" if rr else "no rent shown"),
                                price_status="listed" if rr else "not_publicly_listed"))
    return rows


def rates_table_rows(url, params):
    """University rate page of plain tables with a Community column (housing.ucf.edu/rates/: Community / Room Type /
    Building / Fall 2027 / Spring 2028 / Sum. C 2028, UCF 2026-12-14; university_rates wants '<Name> Rates' headings
    and finds nothing). params.community picks the rows (first cell, case and trailing * ignored); params.period_col
    (regex, default '^Fall') picks the price column. One row per room type, per person per semester, NOT converted:
    price_basis per_semester, label and availability say so. Other periods of the same row go in availability."""
    import html as _h
    h = HX.fetch(url)
    txt = lambda x: _h.unescape(re.sub(r"<[^>]+>|\s+", " ", x)).strip()
    want = params["community"].strip().lower()
    pc = re.compile(params.get("period_col") or r"^Fall", re.I)
    rows, seen = [], set()
    for tb in re.findall(r"<table[\s\S]*?</table>", h or "", re.I):
        trs = re.findall(r"<tr[\s\S]*?</tr>", tb, re.I)
        if not trs:
            continue
        head = [txt(c) for c in re.findall(r"<t[hd][^>]*>([\s\S]*?)</t[hd]>", trs[0], re.I)]
        cols = [j for j, c in enumerate(head) if pc.search(c)]
        if not cols:
            continue
        for tr in trs[1:]:
            cells = [txt(c) for c in re.findall(r"<t[hd][^>]*>([\s\S]*?)</t[hd]>", tr, re.I)]
            if len(cells) < len(head) or cells[0].rstrip("*").strip().lower() != want:
                continue
            room, bldg = cells[1], cells[2] if len(cells) > 2 else ""
            amt = HX._num(cells[cols[0]]) if "$" in cells[cols[0]] else ""
            key = (room, bldg, amt)
            if amt == "" or key in seen:
                continue
            seen.add(key)
            bb = re.search(r"(\d)\s*/\s*(\d)", room)
            others = "; ".join(f"{head[j]} {cells[j]}" for j in range(3, len(head)) if j != cols[0] and "$" in cells[j])
            rows.append(HX._row(unit_or_floorplan_label=f"{room} ({bldg}) [per person, per semester]",
                                beds=bb.group(1) if bb else "", baths=bb.group(2) if bb else "",
                                base_rent=amt, price_basis="per_semester",
                                availability=f"university rate: ${amt:,.2f} per person per semester ({head[cols[0]]}), not a monthly rent"
                                             + (f"; {others}" if others else ""),
                                price_status="listed"))
    return rows


def krg_units(url, params):
    """Kohr Royer Griffith community page (krgre.com/community-details/?propid=<n>, Ohio State 2026-12-14): one card
    per available unit, h3 street address + unit, a description line ("1st Month Free with a 13 Month Lease - 1 Bedroom
    1st Floor Flat - ..."), rent in data-remove-cents, beds in the inline script (var beds = "2") and baths in
    data-trim-point-zero. The beds field is used, not the description: the unit-details page of 722 Thurber C says
    "2 bedroom, 1 bath" where the card title says "1 Bedroom". One row per listed unit; none -> placeholder row."""
    h = HX.fetch(url)
    match = [" ".join(m.lower().split()) for m in params.get("address_match") or []]
    rows = []
    for m in re.finditer(r'<div class="col-right">\s*<h3[^>]*>(.*?)</h3>\s*<p>(.*?)</p>([\s\S]*?)(?=<div class="col-right">|</section>)', h or ""):
        addr = " ".join(_html.unescape(re.sub(r"<[^>]+>", " ", m.group(1))).split())
        if match and not any(addr.lower().startswith(x) for x in match):
            continue
        desc = " ".join(_html.unescape(re.sub(r"<[^>]+>", " ", m.group(2))).split())
        body = m.group(3)
        beds = re.search(r'var beds = "(\d+)"', body)
        bath = re.search(r'data-trim-point-zero="([\d.]+)"', body)
        rent = re.search(r'data-remove-cents="([^"]+)"', body)
        price = _num_or_blank(rent.group(1)) if rent else ""
        promo = "; ".join(x.strip(" -!") for x in re.split(r"\s+-\s+|!\s+", desc) if re.search(r"free|off\b|special", x, re.I))
        cc = HX.parse_concession(promo) if promo else ("", "")
        rows.append(HX._row(unit_or_floorplan_label=addr, beds=beds.group(1) if beds else "",
                            baths=(bath.group(1).replace(".0", "") if bath else ""), base_rent=price,
                            price_basis="listed_unit" if price != "" else "", concessions_raw=promo,
                            concessions_type=cc[0], concessions_value=cc[1],
                            availability=f"listed unit (price for this unit only); {desc}",
                            price_status="listed" if price != "" else "not_publicly_listed"))
    if not rows and "noAvailMsg" in (h or ""):
        rows = [_no_listings("manager page loaded; no unit listed today")]
    return rows


def _equity_attr(tag, name):
    m = re.search(rf'\b{name}="([^"]*)"', tag or "", re.I)
    return " ".join((m.group(1) if m else "").split())


def _equity_visible_price(block):
    """Shown rent on one ea5-unit card, and the struck previous rent when the page prints one.

    The unfurnished block is `<p class="pricing-container">` (not ng-hide). Inside it, the figure
    on the page is `<span ng-show="true" class="pricing">`. The strikethrough span is the old rent.
    The furnished block is ng-hide and its `$0` is not a rent."""
    for m in re.finditer(r"<p\b([^>]*)>([\s\S]*?)</p>", block, re.I):
        attrs, body = m.group(1), m.group(2)
        if "pricing-container" not in attrs or re.search(r"\bng-hide\b", attrs):
            continue
        shown, struck = "", ""
        for sm in re.finditer(r"<span\b([^>]*)>\s*(\$[\d,]+)\s*</span>", body, re.I):
            a, val = sm.group(1), sm.group(2)
            cls = _equity_attr(f"<span {a}>", "class")
            if "strikethrough" in cls and not struck:
                struck = val
            elif 'ng-show="true"' in a and "pricing" in cls and "strikethrough" not in cls and not shown:
                shown = val
        if shown:
            return shown, struck
    return "", ""


def _equity_special(block):
    m = re.search(r'<div class="special-offer"(?![^>]*\bng-hide\b)[^>]*>([\s\S]*?)<p class="fine-print">', block, re.I)
    if not m:
        return ""
    bits = []
    for raw in re.findall(r"<p\b[^>]*>([\s\S]*?)</p>", m.group(1), re.I):
        t = " ".join(_html.unescape(re.sub(r"<[^>]+>", " ", raw)).split())
        if t:
            bits.append(t)
    return "; ".join(bits)


def equity_units(url, params):
    """One Equity Residential property page, one row per rendered apartment (NYU, 2026-12-18).

    Plain HTTP to www.equityapartments.com is Cloudflare 403. A checked-in
    data/<campus>/chrome_pages/<slug>.html capture (params.html_files) is the page box Chrome
    already drew. When that file exists it is parsed and the live URL is not requested.
    Each `<ea5-unit>` card is one apartment: plan name is the floor-plan image alt, unit number
    is the Apply link's unit_number, beds/baths/sqft and the floor word (`Floor 16`, `Penthouse`,
    or none) come from the specs column. The rent is the shown pricing span, not a struck-through
    previous rent and not the hidden furnished `$0`. A struck rent higher than the shown rent is
    `was $N` on the row. A deposit special printed on the card stays in availability; it is not
    subtracted from the rent."""
    h = _saved_html(params)
    if h is None:
        h = HX.fetch(url)
    title = re.search(r"<title>([^<]*)", h or "", re.I)
    if title and re.search(r"just a moment|attention required|captcha|robot challenge", title.group(1), re.I):
        raise RuntimeError("equity page is a bot check, not a unit list")
    if re.search(r"cf-mitigated|sgcaptcha", (h or "")[:2500], re.I):
        raise RuntimeError("equity page is a bot check, not a unit list")
    rows, seen = [], set()
    note = params.get("note") or ""
    for block in re.findall(r"<ea5-unit\b[\s\S]*?</ea5-unit>", h or "", re.I):
        uidm = re.search(r"unit_number=([^&\"']+)", block)
        uid = _html.unescape(uidm.group(1)) if uidm else ""
        shown, struck = _equity_visible_price(block)
        specm = re.search(r'class="col-4 specs"([\s\S]*?)class="col-5', block, re.I)
        spec = " ".join(_html.unescape(re.sub(r"<[^>]+>", " ", specm.group(1) if specm else "")).split())
        bedm = re.search(r"(\d+)\s+Beds?\s*/\s*([\d.]+)\s+Baths?", spec, re.I)
        sqm = re.search(r"([\d,]+)\s*sq\.\s*ft\.\s*/\s*(?:(.*?)\s+)?Available\b", spec, re.I)
        datem = re.search(r"Available\s+(\d{1,2}/\d{1,2}/\d{4})", spec)
        imgm = re.search(r'<img\b[^>]*class="[^"]*floorplan-img[^"]*"[^>]*>', block, re.I)
        alt = _equity_attr(imgm.group(0) if imgm else "", "alt")
        src = _equity_attr(imgm.group(0) if imgm else "", "data-src") or _equity_attr(imgm.group(0) if imgm else "", "src")
        if "nofloorplan" in src:
            src = ""
        beds = bedm.group(1) if bedm else ""
        baths = bedm.group(2) if bedm else ""
        sqft = (sqm.group(1).replace(",", "") if sqm else "")
        floor = (sqm.group(2) or "").strip() if sqm else ""
        price = _num_or_blank(shown)
        was = _num_or_blank(struck)
        name = alt or (f"{beds} Bed" if beds else "Apartment")
        label = " - ".join(x for x in [name, floor, uid] if x)
        key = uid or (label, price)
        if not label or key in seen:
            continue
        seen.add(key)
        was_note = f"was ${int(was)} (struck through on the page)" if was != "" and price != "" and was > price else ""
        special = _equity_special(block)
        date = datem.group(1) if datem else ""
        rows.append(HX._row(
            unit_or_floorplan_label=label, beds=beds, baths=baths, sqft=sqft, base_rent=price,
            price_basis="listed_unit" if price != "" else "",
            concessions_raw=was_note, concessions_type="other" if was_note else "",
            availability="; ".join(x for x in [f"Available {date}" if date else "", "listed unit", special, note] if x),
            layout_image_url=src, price_status="listed" if price != "" else "not_publicly_listed"))
    if not rows and (h or "").strip() and params.get("empty_label"):
        rows = [_no_listings(params["empty_label"])]
    return rows


for _f in (text_rows, sierra_idx_listings, weichert_listings, realtor_unit_pages, udr_floorplans, resman_portal,
           rates_table_rows, krg_units, equity_units):
    HX.EXTRACTORS.setdefault(_f.__name__, _f)


def zrs_fp_cards(url, params):
    """ZRS / Yardi CMS floor-plan cards (sxxweb8cdn `zrs2019` template; villavalenciaorlando.com, UCF 2026-12-14):
    server-rendered article[data-fp] with data-name, data-min-price (Total Monthly Leasing Price, base + mandatory
    fees, or "Call For Pricing"), data-base-unit-price / data-base-price (Base Rent; -1 or 0 = none), data-fee-total or data-fee-total-property +
    -floorplan (mandatory monthly fees; total = base + fees, since one template version puts the base in data-min-price),
    data-min-sqft,
    data-units-available / data-display-unit-availability; beds and baths in .floorplans__floorplan-type ("2 BED •
    2 Bath"). /floorplans/ shows one bedroom tab only, so every /floorplans/<n>bedroom/ (and studio) tab linked from
    it is read too (params.urls overrides); cards dedupe on data-fp. data-max-price is not used: on some cards it is
    the base rent, not a range top. Base and total are kept separately (price_basis base); Call-for-pricing plans
    keep a row with price_label "Call for pricing". Plain HTTP."""
    import lxml.html
    from urllib.parse import urljoin
    h = HX.fetch(url)
    urls = list(params.get("urls") or [])
    if not urls:
        tabs = re.findall(r'href="(/floorplans/(?:studio|\d+bedroom)/?)"', h or "", re.I)
        urls = [url] + [urljoin(url, t) for t in dict.fromkeys(tabs)]
    rows, seen = [], set()
    for i, u in enumerate(urls):
        hh = h if i == 0 and u == url else HX.fetch(u)
        root = lxml.html.fromstring(hh) if (hh or "").strip() else None
        if root is None:
            continue
        for a in root.xpath("//*[@data-fp][@data-name]"):
            fp = a.get("data-fp")
            if fp in seen:
                continue
            seen.add(fp)
            num = lambda k: (lambda v: v if v != "" and v >= HX.MIN_PLAUSIBLE_RENT else "")(HX._num(a.get(k)) if re.match(r"^\d", a.get(k) or "") else "")
            base = num("data-base-unit-price") or num("data-base-price")
            fees = sum(HX._num(a.get(k)) or 0 for k in ("data-fee-total", "data-fee-total-property", "data-fee-total-floorplan")
                       if re.match(r"^\d", a.get(k) or ""))
            # two template versions: data-min-price is the total (base + fees) on one, the base on the other
            total = base + fees if base != "" and fees else num("data-min-price")
            typ = _t(_first(a, f".//*[{_cls('floorplans__floorplan-type')}]"))
            img = _first(a, ".//noscript//img/@src") or _first(a, ".//img/@src") or ""
            img = img if img.startswith("http") else (urljoin(url, img) if img.startswith("/") and "thumbnail" in img else "")
            term = _t(_first(a, f".//*[{_cls('floorplans__floorplan-price-term')}]"))
            avail = a.get("data-display-unit-availability") or (f"{a.get('data-units-available')} available" if a.get("data-units-available") else "")
            priced = base != "" or total != ""
            rows.append(HX._row(unit_or_floorplan_label=a.get("data-name"), beds=_beds(typ) or _beds(a.get("data-name")),
                                baths=_baths(typ), sqft=a.get("data-min-sqft") or "",
                                base_rent=base, total_price_with_mandatory_fees=total if total != base else "",
                                price_basis=("base" if base != "" else "total") if priced else "",
                                availability="; ".join(x for x in [avail, f"{term} lease" if term and priced else "",
                                                                    "base rent + mandatory fees = total monthly leasing price" if base != "" and total != "" and total != base else ""] if x),
                                layout_image_url=img, price_status="listed" if priced else "not_publicly_listed",
                                **({} if priced else {"price_label": "Call for pricing"})))
    return rows


HX.EXTRACTORS.setdefault("zrs_fp_cards", zrs_fp_cards)


# ---------------------------------------------------------------------------------------------------------------------
# Local realtor / manager feeds (realtor pass, ASU + OSU, 2026-12-14). One feed often carries several of our buildings
# (Kenneth James Realty's Tempe condos-for-rent search: ~17 pages, sale and rent cards mixed). It is scanned once per
# process and split by street address. Rows are listed units (price for that unit only); a feed that loads but lists no
# unit of the building gives one "(no active listings)" row. Opt-in by config; detect() does not propose them.
# | sierra_idx_feed      | paged Sierra IDX search, rent cards only ("$X / month"), split by params.address_match |
# | appfolio_units       | AppFolio public listings page (div.listing-item cards), strict street-address match    |
# | propertyware_listings| Propertyware website listing widget (connect.propertyware.com JSON), by address        |
# | sevenrent_units      | 7rent.com (Wix) community page -> one page per unit, kept with its status and date     |
# | combined_listings    | several of the above for one building, deduped by unit                                 |
# | wp_floorplan_cpt     | wp-json/wp/v2/floorplan post type with Entrata meta (price_min, image_url), one row per plan |
# | amli_floorplans      | amli.com tRPC floorplansAllUnits, one row per open unit, unpriced row per closed plan    |
# | camden_next          | camdenliving.com available-apartments __NEXT_DATA__, one row per plan (base + total)    |
# ---------------------------------------------------------------------------------------------------------------------
import threading as _threading
import urllib.parse
import time as _time

_ABBR = [(r"\bstreet\b", "st"), (r"\bavenue\b", "ave"), (r"\bdrive\b", "dr"), (r"\broad\b", "rd"), (r"\blane\b", "ln"),
         (r"\bboulevard\b", "blvd"), (r"\bparkway\b", "pkwy"), (r"\bwest\b", "w"), (r"\beast\b", "e"),
         (r"\bnorth\b", "n"), (r"\bsouth\b", "s")]


def _addr_norm(s):
    """'1117 E. 8th St. #B2005, Tempe, AZ' -> '1117 e 8th st #b2005' (street part only, lower case, unit as #x)."""
    s = (s or "").split(",")[0].lower().replace(".", " ")
    for a, b in _ABBR:
        s = re.sub(a, b, s)
    s = re.sub(r"\s*(?:#\s*)?\b(?:unit|apt|apartment|suite|ste)\b\s*#?\s*", " #", s)
    s = re.sub(r"#\s*#", "#", s)
    s = re.sub(r"#\s+", "#", s)
    return " ".join(s.split())


def _addr_label(s):
    """Display label for a unit: the street part with '#Unit 214' / 'Unit 3014' / 'Apt 104' -> '#214'."""
    s = (s or "").split(",")[0].replace(".", " ")
    s = re.sub(r"\s*(?:#\s*)?\b(?:Unit|Apt|Apartment|Suite|Ste)\b\s*#?\s*", " #", s, flags=re.I)
    s = re.sub(r"#\s*#", "#", s)
    s = re.sub(r"#\s+", "#", s)
    for a, b in _ABBR:
        s = re.sub(a, b.upper() if len(b) == 1 else b.capitalize(), s, flags=re.I)
    return " ".join(s.split())


def _addr_matches(addr, match):
    """params.address_match: street prefixes ("1111 W University Dr"); matched on normalized words, so '1111 W
    University Dr #2011' and '1111 West University Drive #3014' match and '11111 W University' does not."""
    a = _addr_norm(addr)
    for m in match or []:
        m = _addr_norm(m)
        if a == m or a.startswith(m + " ") or a.startswith(m + "#"):
            return True
    return False


_SIERRA_FEED = {}
_SIERRA_LOCK = _threading.Lock()
_SIERRA_TTL_S = 3600


def _sierra_feed(url, max_pages=40, delay_s=1.0):
    """Every card of a paged Sierra IDX search (`?pg=N`), parsed once per process (cached one hour): the five Tempe
    condo buildings on kennethjamesrealty.com/tempe-condos-for-rent/ read one 17-page scan, not five. The page count is
    read from page 1's pager; pages are fetched until one has no card. A page that fails twice raises, so a broken scan
    is a failure, not '(no active listings)'."""
    import lxml.html
    base = re.sub(r"[?&]pg=\d+", "", url).rstrip("?&")
    with _SIERRA_LOCK:
        hit = _SIERRA_FEED.get(base)
        if hit and _time.time() - hit[0] < _SIERRA_TTL_S:
            return hit[1]
        sep = "&" if "?" in base else "?"
        cards, last = [], None
        for pg in range(1, max_pages + 1):
            u = f"{base}{sep}pg={pg}"
            for attempt in (0, 1):
                try:
                    h = HX.fetch(u)
                    break
                except Exception:
                    if attempt:
                        raise
                    _time.sleep(5)
            root = lxml.html.fromstring(h) if (h or "").strip() else None
            found = root.xpath(f"//div[{_cls('si-listing')}][@data-url]") if root is not None else []
            if pg == 1:
                nums = [int(x) for x in re.findall(r"[?&]pg=(\d+)", h or "")]
                last = max(nums) if nums else 1
            if not found:
                break
            for c in found:
                info = {}
                for d in c.xpath(f".//*[{_cls('si-listing__info')}]/div"):
                    info[_t(_first(d, f".//*[{_cls('si-listing__info-label')}]")).lower()] = \
                        _t(_first(d, f".//*[{_cls('si-listing__info-value')}]"))
                mls = re.search(r"#:\s*(\w+)", _t(_first(c, f".//*[{_cls('si-listing__footer')}]")))
                cards.append({"addr": _t(_first(c, f".//*[{_cls('si-listing__title-main')}]")),
                              "price_text": _t(_first(c, f".//*[{_cls('si-listing__photo-price')}]")),
                              "data_price": _first(c, ".//@data-price") or "",
                              "status": _t(_first(c, f".//*[{_cls('si-listing__photo-label')}]")),
                              "info": info, "mls": mls.group(1) if mls else "", "href": c.get("data-url") or ""})
            if pg >= max(last or 1, 1) and len(found) < 20:
                break
            _time.sleep(delay_s)
        _SIERRA_FEED[base] = (_time.time(), cards)
        return cards


def sierra_idx_feed(url, params):
    """Paged Sierra Interactive IDX search of a local brokerage that mixes sale and rent cards and covers many buildings
    (kennethjamesrealty.com/tempe-condos-for-rent/, ASU 2026-12-14). sierra_idx_listings reads one page of a saved
    search for one building and takes data-price as rent; this one scans every page once (shared by all buildings on
    the same url), keeps only rent cards ("$1,750 / month"; params.rent_only, default true), and keeps the cards whose
    street address starts with one of params.address_match. Cards labelled Sold / Leased are skipped. params.max_rent
    drops a card above it (a furnished short-stay listing: Vale #2008 "$5,500 / month" is Jan-Apr seasonal, 'not
    available for 12 month lease'). One listed_unit row per MLS unit; none -> one "(no active listings)" row."""
    cards = _sierra_feed(url, int(params.get("max_pages") or 40))
    match = params.get("address_match") or []
    rent_only = params.get("rent_only", True)
    max_rent = params.get("max_rent")
    rows, seen, dropped = [], set(), []
    for c in cards:
        if not c["addr"] or not _addr_matches(c["addr"], match):
            continue
        if rent_only and not re.search(r"/\s*month", c["price_text"], re.I):
            continue
        if re.search(r"sold|leased|rented|closed|off market|expired|withdrawn", c["status"], re.I):
            continue
        key = c["mls"] or _addr_norm(c["addr"])
        if key in seen:
            continue
        seen.add(key)
        price = _num_or_blank(c["data_price"] or _price(c["price_text"]))
        if max_rent and price != "" and price > float(max_rent):
            dropped.append(f"{_addr_label(c['addr'])} ${int(price)}")
            continue
        info = c["info"]
        rows.append(HX._row(unit_or_floorplan_label=_addr_label(c["addr"]), beds=_bed_norm(info.get("beds", "")),
                            baths=(re.match(r"\d+(?:\.\d)?", info.get("baths", "")) or [""])[0],
                            sqft=info.get("sq.ft.", "").replace(",", ""), base_rent=price,
                            price_basis="listed_unit" if price != "" else "",
                            availability="; ".join(x for x in ["listed unit (price for this unit only)",
                                                                f"MLS {c['mls']}" if c["mls"] else "",
                                                                f"baths as listed {info.get('baths')}" if re.search(r"[^\d.]", info.get("baths", "")) else "",
                                                                params.get("note") or ""] if x),
                            price_status="listed" if price != "" else "not_publicly_listed"))
    if not rows and cards:
        rows = [_no_listings("realtor feed loaded (%d cards); no unit of this building is listed for rent today%s"
                             % (len(cards), f"; dropped over max_rent: {', '.join(dropped)}" if dropped else ""))]
    return rows


def appfolio_units(url, params):
    """AppFolio public listings page of a local manager (gerson.appfolio.com/listings, ASU 2026-12-14): one
    div.listing-item card per vacant unit with RENT, Square Feet, Bed / Bath, Available and the street address.
    appfolio_smart matches a building by property filter / 150 m radius / same street +-80 house numbers and labels the
    rows as plan rent; a manager with many small Tempe buildings on one street needs the exact street address
    (params.address_match), and these rows are single units. The card title is kept as the concession when it names
    one ("1st FULL MONTH RENT FREE!!!"). One listed_unit row per unit; none -> one "(no active listings)" row.
    Opt-in (Purdue 2026-12-15): params.split_listings keeps every card when a manager prints the unit after a comma
    ("351 S. Chauncey, 5") or posts several layouts under the bare street address (label = unit, else the card title);
    params.per_person_match is a regex on the card text, a match notes the rent as per person.
    Opt-in (Minnesota 2026-12-15): AppFolio prints 300 cards a page; params.pages = the most pages to read (stops when
    no next-page link is printed). params.skip_stale drops a card whose words only name past years ("for Sept 2024")
    unless its Available field is a date: managers leave old posts up as "Available NOW".
    Opt-in (Washington 2026-12-15): params.label_unit labels a row with the unit printed in the address ("..., Apt A406,
    Seattle" -> "#A406"), else with bed / bath, never with the ad title; params.drop_cards is a regex on address + title
    for cards that are no apartment (parking, moorage)."""
    import datetime
    import lxml.html
    portal = (params.get("portal") or url).rstrip("/")
    page = portal if portal.endswith("/listings") else portal + "/listings"
    h = HX.fetch(page)
    root = lxml.html.fromstring(h)
    for k in range(2, int(params.get("pages") or 1) + 1):
        if not re.search(rf"[?&;]page={k}\b", h or ""):
            break
        h = HX.fetch(f"{page}?page={k}")
        root.extend(lxml.html.fromstring(h).xpath(f"//div[{_cls('listing-item')}]"))
    match = params.get("address_match") or []
    rows, seen, n = [], set(), 0
    for c in root.xpath(f"//div[{_cls('listing-item')}]"):
        addr = _t(_first(c, f".//*[{_cls('js-listing-address')}]"))
        if not addr:
            continue
        n += 1
        split = params.get("split_listings")
        ident = " ".join(_t(c).split()) if split else _addr_norm(addr)
        if not _addr_matches(addr, match) or ident in seen:
            continue
        seen.add(ident)
        facts = {}
        for d in c.xpath(f".//div[{_cls('detail-box__item')}]"):
            facts[_t(_first(d, ".//dt")).lower()] = _t(_first(d, ".//dd"))
        if params.get("skip_stale") and not re.search(r"\d/\d", facts.get("available", "")):
            yrs = [int(y) for y in re.findall(r"\b20[12]\d\b", _t(c))]
            if yrs and max(yrs) < datetime.date.today().year:
                continue
        price = _num_or_blank(facts.get("rent") or (facts.get("bed rent", "") if params.get("label_unit") else ""))
        bb = facts.get("bed / bath", "")
        title = _t(_first(c, f".//*[{_cls('js-listing-title')}]"))
        promo = title if re.search(r"free|\boff\b|special|discount", title, re.I) else ""
        cc = HX.parse_concession(promo) if promo else ("", "")
        avail = facts.get("available", "")
        label = _addr_label(addr)
        if split:
            um = re.match(r"[^,]+,\s*#?([A-Za-z]?\d{1,4}[A-Za-z]?)\s*,", addr)
            if um:
                label = f"{label} #{um.group(1)}"
            elif not re.search(r"#|\s-\s", label):
                label = f"{label} - {title[:70]}" if title else label
        if params.get("drop_cards") and re.search(params["drop_cards"], addr + " | " + title, re.I):
            continue
        if params.get("label_unit"):
            um = re.match(r".*?\b\d+\s*[A-Za-z. ]*?(?:[,#]|\s-|\b(?:Unit|Apt|Apr)\b|(?<=NE)\s|(?<=Street)\s)[\s,#-]*(?:(?:Unit|Apt|Apr|No)\b\.?\s*#?)?([A-Z]{0,2}-?\d{1,4}[A-Z]?|[A-Z])(?=\s*,)", re.sub(r"^(\d+) - ", r"\1 ", addr), re.I)
            label = f"#{um.group(1)}" if um else re.sub(r"\s*/\s*", " / ", bb) or label
        pp = params.get("per_person_match") and re.search(params["per_person_match"], _t(c), re.I)
        for rx, what in params.get("price_match") or []:   # opt-in (Penn State 2026-12-15): card with "Call for rent" whose text says "$1,850/person $3,700/unit"
            pm = price == "" and re.search(rx, _t(c), re.I)
            if pm:
                price, label = _num_or_blank(pm.group(1)), label + (f" ({what})" if what else "")
        rows.append(HX._row(unit_or_floorplan_label=label, beds=_bed_norm(bb) or _beds(bb), baths=_baths(bb),
                            sqft=facts.get("square feet", "").replace(",", ""), base_rent=price,
                            price_basis="listed_unit" if price != "" else "", concessions_raw=promo,
                            concessions_type=cc[0], concessions_value=cc[1],
                            availability="; ".join(x for x in ["listed unit (price for this unit only)",
                                                                f"available {avail}" if avail else "",
                                                                "rent is per person" if pp else "",
                                                                params.get("note") or ""] if x),
                            price_status="listed" if price != "" else "not_publicly_listed"))
    if not rows and ("listing-item" in (h or "") or re.search(r"no vacancies|no listings", h or "", re.I)):
        rows = [_no_listings(f"manager listings page loaded ({n} units); no unit of this building is listed today")]
    return rows


def propertyware_listings(url, params):
    """Propertyware website listing widget (Nexus Property Management Tempe office, nexuspropertymanagement.com/
    arizona/tempe/vacancies, ASU 2026-12-14). The page holds div#pw-listing-widget with data-customer-id (the public
    API key), data-website-id and data-widget-id; listing.min.js posts the key to connect.propertyware.com/auth/apikey
    for a bearer token and reads /api/marketing/listings (JSON: address, target_rent, no_bedrooms, no_bathrooms,
    total_area, available_date, marketing_name). The ids are read from the page on every run (params override).
    One listed_unit row per unit whose address matches params.address_match; none -> "(no active listings)"."""
    import urllib.request
    from urllib.parse import urlencode
    ids = {k: params.get(k) for k in ("api_key", "website_id", "widget_id")}
    if not all(ids.values()):
        h = HX.fetch(url)
        for k, attr in (("api_key", "data-customer-id"), ("website_id", "data-website-id"), ("widget_id", "data-widget-id")):
            m = re.search(attr + r'="([^"]+)"', h or "")
            ids[k] = ids[k] or (m.group(1) if m else None)
    if not all(ids.values()):
        raise ValueError("propertyware widget ids not found on the page")
    api = "https://connect.propertyware.com"
    hdr = {"User-Agent": HX.UA, "Content-Type": "application/json"}
    req = urllib.request.Request(api + "/auth/apikey", method="POST", headers={**hdr, "Authorization": "Apikey " + ids["api_key"]})
    with urllib.request.urlopen(req, timeout=30) as r:
        tok = json.load(r)["access-key"]
    q = urlencode({"website_id": ids["website_id"], "widget_id": ids["widget_id"], "include_for_rent": "true",
                   "include_for_sale": "false"})
    req = urllib.request.Request(f"{api}/api/marketing/listings?{q}", headers={**hdr, "Authorization": "Bearer " + tok})
    with urllib.request.urlopen(req, timeout=30) as r:
        items = json.load(r)
    match = params.get("address_match") or []
    rows = []
    for x in items or []:
        addr = " ".join(x.get(k) or "" for k in ("address", "address2")).strip()
        if not addr or not _addr_matches(addr, match) or x.get("is_for_sale"):
            continue
        price = _num_or_blank(x.get("target_rent"))
        ba = x.get("no_bathrooms")
        rows.append(HX._row(unit_or_floorplan_label=_addr_label(addr), beds=str(x.get("no_bedrooms") or ""),
                            baths=(str(ba).replace(".0", "") if ba not in (None, "") else ""),
                            sqft=str(int(x["total_area"])) if x.get("total_area") else "", base_rent=price,
                            price_basis="listed_unit" if price != "" else "",
                            concessions_raw=x.get("specials") or "",
                            availability="; ".join(y for y in ["listed unit (price for this unit only)",
                                                                f"available {x['available_date']}" if x.get("available_date") else "",
                                                                params.get("note") or ""] if y),
                            price_status="listed" if price != "" else "not_publicly_listed"))
    if not rows:
        rows = [_no_listings(f"manager vacancy feed loaded ({len(items or [])} units); no unit of this building is listed today")]
    return rows


def sevenrent_units(url, params):
    """7rent.com (Wix site of a Columbus landlord; Park Place, 90 E 8th Ave, OSU 2026-12-14). The community page
    (7rent.com/90e8thave) links one page per unit ('90 East 8th Avenue #5 2bd/2ba ...' -> /90-e-8th-ave-5); each unit
    page prints '$1,845 per month Deposit ... 2 Bedrooms 2 Baths 1,472 square feet, incl basement Status: Leased
    Available: August 1, 2027'. Wix can split a number ('$1,84 5'), so digits are re-joined. Unit links are read from
    the community page on every run (params.unit_link: regex of the unit URL; params.urls overrides). Every unit with
    a price is a listed_unit row, also when leased: its status and next available date go in availability. No unit
    page priced -> one "(no active listings)" row."""
    from webtext import to_text
    urls = list(params.get("urls") or [])
    if not urls:
        h = HX.fetch(url)
        pat = params.get("unit_link") or r"https?://(?:www\.)?7rent\.com/[a-z0-9]+(?:-[a-z0-9]+)*-\d+"
        urls = list(dict.fromkeys(re.findall(r'href="(' + pat + r')"', h or "")))
        urls.sort(key=lambda u: int(re.search(r"(\d+)$", u).group(1)) if re.search(r"(\d+)$", u) else 0)
    rows, gone = [], []
    for u in urls:
        try:
            h = HX.fetch(u)
        except Exception as e:
            gone.append(f"{u.rsplit('/', 1)[-1]}: {str(e)[:40]}")
            continue
        t = " ".join(to_text(h or "", keep_links=False, limit=300000).replace("\u200b", " ").split())
        head = re.search(r"(\d+\s+(?:East|West|North|South|[EWNS])\s+[\w ]+?(?:Avenue|Ave|Street|St|Road|Rd)\s*#\s*\w+)\s+Make an appointment", t)
        pm = re.search(r"\$\s?([\d][\d,\s]{2,8}?)\s*per month", t)
        price = _num_or_blank(re.sub(r"[\s,]", "", pm.group(1))) if pm else ""
        st = re.search(r"Status:\s*([A-Za-z ]+?)\s+Available:", t)
        av = re.search(r"Available:\s*([A-Z][a-z]+\.? \d{1,2}, \d{4}|now|immediately|.{3,60}?)\s+Description:", t, re.I)
        bm = re.search(r"\b(\d+)\s*Bedrooms?\b", t)
        bam = re.search(r"\b(\d+(?:\.\d)?)\s*Baths?\b", t)
        sm = re.search(r"\b([\d,]{3,6})\s*square feet(, incl basement)?", t, re.I)
        label = _addr_label(head.group(1)) if head else u.rsplit("/", 1)[-1]
        label = re.sub(r"\bEast\b", "E", re.sub(r"\bAvenue\b", "Ave", label))
        if price == "":
            gone.append(f"{label}: no price")
            continue
        rows.append(HX._row(unit_or_floorplan_label=label, beds=bm.group(1) if bm else "", baths=bam.group(1) if bam else "",
                            sqft=sm.group(1).replace(",", "") if sm else "", base_rent=price, price_basis="listed_unit",
                            availability="; ".join(x for x in ["listed unit (price for this unit only)",
                                                                f"status {st.group(1).strip()}" if st else "",
                                                                f"available {av.group(1)}" if av else "",
                                                                "sqft incl. finished basement" if sm and sm.group(2) else "",
                                                                params.get("note") or ""] if x),
                            price_status="listed"))
    if not rows:
        rows = [_no_listings("manager unit pages loaded; no unit priced today" + (f" ({'; '.join(gone)})" if gone else ""))]
    return rows


def combined_listings(url, params):
    """Several listed-unit sources for one building (a condo whose owners list through different brokers / managers:
    Hermosa Place = Gerson AppFolio + Kenneth James IDX, The Vale = Kenneth James IDX + Nexus Propertyware; ASU
    2026-12-14). params.sources: [{backend, url, params}], run in order; rows are concatenated and deduped by unit
    (the normalized street address + unit), the first source winning. Each source's '(no active listings)' row is
    dropped; when no source has a unit the result is one such row. A source that raises is noted in availability;
    if every source raises, the error is raised (extraction failed, not 'no listings')."""
    import listing_adapters as LA
    rows, seen, errs, ok = [], set(), [], 0
    for s in params.get("sources") or []:
        try:
            got = HX.EXTRACTORS[s["backend"]](s.get("url") or url, LA._abs_params(s.get("params"))) or []
            ok += 1
        except Exception as e:
            errs.append(f"{s['backend']}: {str(e)[:60]}")
            continue
        for r in got:
            lab = r.get("unit_or_floorplan_label") or ""
            if not lab or lab.startswith("("):
                continue
            k = _addr_norm(lab)
            if k in seen:
                continue
            seen.add(k)
            src = urlparse_host(s.get("url") or url)
            r = dict(r, availability="; ".join(x for x in [r.get("availability"), f"source {src}"] if x))
            rows.append(r)
    if not ok and errs:
        raise RuntimeError("; ".join(errs))
    if not rows:
        rows = [_no_listings("all listing sources loaded; no unit of this building is listed today"
                             + (f" (failed: {'; '.join(errs)})" if errs else ""))]
    elif errs:
        rows = [dict(r, availability=r["availability"] + f"; other source failed ({'; '.join(errs)})") for r in rows]
    return rows


def urlparse_host(u):
    from urllib.parse import urlparse
    return (urlparse(u or "").hostname or "").replace("www.", "")


def camden_next(url, params):
    """Camden Living community page (camdenliving.com/apartments/<city-st>/<community>/available-apartments, Next.js;
    Camden Tempe, ASU 2026-12-14). __NEXT_DATA__ props.pageProps.data.availableApartments lists every plan with an
    available unit: name, bedrooms, bathrooms, squareFeet, monthlyRent (lowest unit's base rent), totalMonthlyRent (with
    the mandatory monthly fees), leaseTerm, moveInDate, availableUnits, media.floorPlanImage. The community page's
    suggestedFloorPlans has only the first 10 plans (text read got 4), so the available-apartments page is read: one
    row per plan, base and total kept apart. Plain HTTP 200."""
    page = url if url.rstrip("/").endswith("available-apartments") else url.rstrip("/") + "/available-apartments"
    h = HX.fetch(page)
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', h or "", re.S)
    if not m:
        return []
    data = json.loads(m.group(1))["props"]["pageProps"].get("data") or {}
    rows = []
    for x in data.get("availableApartments") or []:
        base, total = _num_or_blank(x.get("monthlyRent")), _num_or_blank(x.get("totalMonthlyRent"))
        mv = (x.get("moveInDate") or "")[:10]
        priced = base != "" or total != ""
        rows.append(HX._row(unit_or_floorplan_label=x.get("name") or "", beds=str(x.get("bedrooms") or ""),
                            baths=str(x.get("bathrooms") or ""), sqft=str(x.get("squareFeet") or ""), base_rent=base,
                            total_price_with_mandatory_fees=total if total != base else "",
                            price_basis=("base" if base != "" else "total") if priced else "",
                            concessions_raw=x.get("floorPlanBanner") if re.search(r"free|off\b|special", x.get("floorPlanBanner") or "", re.I) else "",
                            availability="; ".join(y for y in [f"{x.get('availableUnits')} available" if x.get("availableUnits") else "",
                                                                f"move-in from {mv}" if mv else "",
                                                                f"{x.get('leaseTerm')}-month lease" if x.get("leaseTerm") else "",
                                                                "lowest unit's base rent; total adds mandatory monthly fees" if total != "" and total != base else "",
                                                                params.get("note") or ""] if y),
                            layout_image_url=((x.get("media") or {}).get("floorPlanImage") or ""),
                            price_status="listed" if priced else "not_publicly_listed"))
    return rows


def amli_floorplans(url, params):
    """AMLI community page (amli.com/apartments/<region>/<area>/<community>/floorplans, Next.js + tRPC; AMLI 8800, FIU
    2026-12-15). The page text shows four prices; amli.floorplansAllUnits lists every plan with its open units (unitNumber,
    baseRent, totalRent, squareFeet, rpAvailableDate) and plan image. Plain HTTP 200, no key. params.amli_property_id and
    params.property_id are the two ids in the page's own call. One row per unit; a plan with no open unit keeps one
    unpriced row."""
    from urllib.parse import quote
    q = json.dumps({"0": {"json": {"amliPropertyId": int(params["amli_property_id"]), "propertyId": params["property_id"],
                                   "limit": False}}}, separators=(",", ":"))
    d = json.loads(HX.fetch("https://www.amli.com/api/trpc/amli.floorplansAllUnits?batch=1&input=" + quote(q, safe="")))
    rows = []
    for x in d[0]["result"]["data"]["json"] or []:
        name = x.get("floorplanName") or ""
        img = ((((x.get("cms") or {}).get("data") or {}).get("main_image") or {}).get("url") or "").split("&rect=")[0]
        lo, hi = x.get("sqftMin"), x.get("sqftMax")
        base = dict(beds=str(x.get("bedroomMax") if x.get("bedroomMax") is not None else ""),
                    baths=str(x.get("bathroomMax") or ""), layout_image_url=img)
        units = [u for u in x.get("units") or [] if not u.get("affordableUnit")]
        for u in units:
            b, t = _num_or_blank(u.get("baseRent")), _num_or_blank(u.get("totalRent"))
            rows.append(HX._row(unit_or_floorplan_label=f"{name} \u2014 Unit {u.get('unitNumber')}", sqft=str(u.get("squareFeet") or ""),
                                base_rent=b, total_price_with_mandatory_fees=t if t != b else "",
                                price_basis=("base" if b != "" else "total") if (b != "" or t != "") else "",
                                availability=f"Available {u.get('rpAvailableDate')}" if u.get("rpAvailableDate") else "",
                                price_status="listed" if (b != "" or t != "") else "not_publicly_listed", **base))
        if not units:
            rows.append(HX._row(unit_or_floorplan_label=name, sqft=str(lo) if lo == hi else f"{lo}-{hi}",
                                availability="no available units listed", price_status="not_publicly_listed", **base))
    return rows


def wp_floorplan_cpt(url, params):
    """AgencyFIFTY3 WordPress sites with Entrata synced into a `floorplan` post type (Lapis, Terrazul; FIU 2026-12-15).
    {site}/wp-json/wp/v2/floorplan lists every plan; meta carries bedrooms, bathrooms, size_min/max, price_min/max,
    available_units, image_url, last_sync. The same numbers are the page's "Starting at $X" cards. One row per plan."""
    import html as _html
    from urllib.parse import urlparse
    site = "{0.scheme}://{0.netloc}".format(urlparse(url))
    rows = []
    for x in json.loads(HX.fetch(site + "/wp-json/wp/v2/floorplan?per_page=100")):
        m = x.get("meta") or {}
        lo, hi = _num_or_blank(m.get("price_min")), _num_or_blank(m.get("price_max"))
        lo, hi = (lo if lo else ""), (hi if hi else "")
        a, b = str(m.get("size_min") or ""), str(m.get("size_max") or "")
        n = str(m.get("available_units") or "0")
        rows.append(HX._row(unit_or_floorplan_label=" ".join(_html.unescape((x.get("title") or {}).get("rendered") or "").split()),
                            beds=str(m.get("bedrooms") or ""), baths=str(m.get("bathrooms") or ""),
                            sqft=a if a == b or not b else f"{a}-{b}", base_rent=lo, price_basis="base" if lo != "" else "",
                            availability="; ".join(y for y in [f"{n} available" if n != "0" else "", f"up to ${hi:,.0f}" if hi and hi != lo else "",
                                                               params.get("note") or ""] if y),
                            layout_image_url=m.get("image_url") or "", price_status="listed" if lo != "" else "not_publicly_listed"))
    return rows


for _f in (sierra_idx_feed, appfolio_units, propertyware_listings, sevenrent_units, combined_listings, camden_next, amli_floorplans, wp_floorplan_cpt):
    HX.EXTRACTORS.setdefault(_f.__name__, _f)


_OLL_CARD_RE = re.compile(
    r"(?is)<h6[^>]*>\s*([^<]+?)\s*</h6>\s*"
    r"<p[^>]*>\s*([^<]*?sq\s*ft[^<]*)\s*</p>\s*"
    r"<small[^>]*>\s*([^<]*\$[\d,]+[^<]*)\s*</small>"
)


def _realpage_oll_capture(params):
    """Rendered OLL HTML from params.page_file or params.html_files.

    oll-leasing answers Akamai 403 (Access Denied) to plain HTTP from this box. A checked-in
    chrome_pages capture is the page the shared Chrome already drew. Returns "" when no such
    file is present, so a pin with empty params still opens dom_realpage_oll.js."""
    import os
    from listing_post import resolve_repo_file
    params = params or {}
    paths = []
    page = params.get("page_file")
    if isinstance(page, str) and page.strip():
        paths.append(page)
    for f in params.get("html_files") or []:
        if isinstance(f, str) and f.strip() and f not in paths:
            paths.append(f)
    for f in paths:
        path = resolve_repo_file(f)
        if not os.path.exists(path):
            continue
        text = open(path, errors="replace").read()
        if "sq ft" in text and "$" in text and ("fp-card" in text or "Check Availability" in text):
            return text
    return ""


def _realpage_oll_cards_from_html(html):
    """Same card fields dom_realpage_oll.js reads, from a saved render: h6 name, beds/baths/sqft line,
    $X* or $X - $Y*, (N) Available or Check Availability, and the dimg background URL."""
    cards = []
    for m in _OLL_CARD_RE.finditer(html or ""):
        name, info, price = (" ".join(x.split()) for x in m.groups())
        before = (html or "")[max(0, m.start() - 4000):m.start()]
        after = (html or "")[m.end():m.end() + 2500]
        imgs = re.findall(r"https://capi\.myleasestar\.com/v2/dimg/\d+/\d+x\d+/\d+\.jpg", before)
        avail_m = re.search(r"(?is)<button[^>]*>\s*(\(\d+\)\s*Available|Check Availability)\s*</button>", after)
        cards.append({"name": name, "info": info, "price": price,
                      "avail": " ".join(avail_m.group(1).split()) if avail_m else "",
                      "img": imgs[-1] if imgs else ""})
    return cards


def _realpage_oll_rows(cards, params):
    params = params or {}
    rows = []
    for c in cards:
        info, ptxt = c.get("info") or "", c.get("price") or ""
        ps = [int(x.replace(",", "")) for x in re.findall(r"\$\s?([\d,]{3,6})", ptxt)]
        lo, hi = (min(ps), max(ps)) if ps else ("", "")
        avail = c.get("avail") or ""
        n = re.search(r"\((\d+)\)\s*Available", avail)
        img = re.sub(r"/\d+x\d+/", "/1000x1000/", c.get("img") or "")
        head = (f"advertised range ${lo}-${hi}" if ps and hi > lo else f"advertised from ${lo}" if ps else "plan listed with no price")
        rows.append(HX._row(unit_or_floorplan_label=c.get("name") or "", beds=_beds(info), baths=(re.search(r"(\d(?:\.\d)?)\s*Baths?", info) or [None, ""])[1], sqft=_sqft(info),
                            base_rent=lo, price_basis=("advertised_range" if ps and hi > lo else "advertised_from") if ps else "",
                            availability="; ".join(x for x in [head, f"{n.group(1)} available" if n else "no unit open for the default move-in date",
                                                               "price subject to change (RealPage OLL)", params.get("note") or ""] if x),
                            layout_image_url=img, price_status="listed" if ps else "not_publicly_listed"))
    return rows


def _realpage_oll_live_cards(url):
    import os, subprocess
    from pathlib import Path
    npm_root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    r = subprocess.run(["node", str(Path(__file__).resolve().parent / "dom_realpage_oll.js"), url], capture_output=True,
                       text=True, timeout=200, env={**os.environ, "NODE_PATH": npm_root})
    try:
        return json.loads(r.stdout or "[]")
    except ValueError:
        return []


def realpage_oll(url, params):
    """RealPage Online Leasing floor-plan search (oll-leasing.<pmc>.com/oll/?siteId=N#!/oll/search-floorplan; The Deco,
    OSU 2026-12-14, Loft Living). Angular app behind DataDome that takes 20-60 s to draw; plain HTTP and render.js get
    "Loading..." or, from this box, Akamai 403 Access Denied. A checked-in chrome_pages capture
    (params.html_files or params.page_file, repo-relative) is parsed in place and the live URL is not requested.
    With no capture, dom_realpage_oll.js waits for the cards in the shared scrape Chrome (which passes the DataDome
    interstitial on its own; never solve a CAPTCHA). One row per plan: name, beds | baths | sqft, "$X*" or "$X - $Y*"
    (advertised from / range for the move-in date the app defaults to), "(N) Available" or "Check Availability", and the
    plan image (capi.myleasestar.com/v2/dimg/<id>/320x320 -> 1000x1000). Plans with no image show "Image not found"."""
    params = params or {}
    saved = _realpage_oll_capture(params)
    cards = _realpage_oll_cards_from_html(saved) if saved else _realpage_oll_live_cards(url)
    return _realpage_oll_rows(cards, params)


HX.EXTRACTORS.setdefault("realpage_oll", realpage_oll)


# Third pass (ASU / UCF / OSU, 2026-12-14) ---------------------------------------------------------------------------
def mri_prospectconnect(url, params):
    """MRI ProspectConnect availability search of a manager (clerelpm.mriprospectconnect.com/Search/Index/<community>;
    Roosevelt Park, ASU 2026-12-14, Clerel Property Management). The page is an empty search form; the plans come from
    POST /Search/Search (form fields incl. __RequestVerificationToken, cookie session, Bedroom "" = any), which returns
    server-rendered div.pc-card per unit type: title, "1 Bed / 1 Bath", the plan image (a[data-src] on
    mricdncus01.azureedge.net) and a button carrying data-rent-range ("1,225.00 – 1,445.00 USD" monthly; the weekly
    figure is a separate span and is ignored), data-available-date and data-term. A "Join Waitlist" button means no unit is
    open: the rent range is still the manager's offer and is kept, with "waitlist" in availability. One row per unit type:
    a range -> advertised_range, one figure -> base. Plain HTTP. No card on a loaded result -> "(no active listings)".
    params.sqft_by_beds {"1": 487}: sqft printed only inside the plan image, read by a person."""
    import http.cookiejar
    import urllib.parse
    import urllib.request
    import lxml.html
    from urllib.parse import quote, urlparse
    m = re.search(r"/Search/Index/(\d+)", url)
    community = str(params.get("community") or (m.group(1) if m else ""))
    pu = urlparse(url)
    base = f"{pu.scheme}://{pu.netloc}"
    index = f"{base}/Search/Index/{community}"
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    hdr = {"User-Agent": HX.UA}
    page = op.open(urllib.request.Request(index, headers=hdr), timeout=60).read().decode("utf-8", "replace")
    form = re.search(r'(?is)<form[^>]*id="pc-search-form".*?</form>', page)
    if not form:
        raise RuntimeError("MRI ProspectConnect: search form not found")
    fields = {}
    for inp in re.finditer(r"(?is)<input[^>]*>", form.group(0)):
        n, v = re.search(r'name="([^"]+)"', inp.group(0)), re.search(r'value="([^"]*)"', inp.group(0))
        if n:
            fields[n.group(1)] = _html.unescape(v.group(1)) if v else ""
    fields.update({"Community": community, "Bedroom": str(params.get("bedroom", ""))})
    req = urllib.request.Request(f"{base}/Search/Search", data=urllib.parse.urlencode(fields).encode(),
                                 headers=dict(hdr, **{"X-Requested-With": "XMLHttpRequest", "Referer": index,
                                                      "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}))
    res = op.open(req, timeout=60).read().decode("utf-8", "replace")
    root = lxml.html.fromstring(res) if res.strip() else None
    rows, seen = [], set()
    for c in (root.xpath(f"//div[{_cls('pc-card')}]") if root is not None else []):
        name = _t(_first(c, f".//*[{_cls('pc-card-title')}]"))
        if not name or name.casefold() in seen:
            continue
        seen.add(name.casefold())
        sub = _t(_first(c, f".//*[{_cls('pc-card-subtitle')}]"))
        btn = _first(c, ".//button[@data-rent-range]")
        rng = (btn.get("data-rent-range") if btn is not None else "") or \
            _t(_first(c, f".//*[{_cls('pc-rent-range')}]//*[{_cls('pc-monthly-rent-option')}]"))
        ps = [v for v in (_num_or_blank(x) for x in re.findall(r"\d[\d,]*(?:\.\d\d)?", rng)) if v != ""]
        lo, hi = (min(ps), max(ps)) if ps else ("", "")
        img = _first(c, ".//a[@data-src]/@data-src") or ""
        img = quote(img, safe=":/?&=#%") if img else ""
        wait = btn is not None and ("pc-join-waitlist-btn" in (btn.get("class") or "") or re.search(r"waitlist", _t(btn), re.I))
        when, term = (btn.get("data-available-date") or "", btn.get("data-term") or "") if btn is not None else ("", "")
        head = (f"advertised range ${int(lo)}-${int(hi)}" if ps and hi > lo else f"rent offer ${int(lo)}" if ps
                else "unit type listed with no price")
        ba = re.search(r"(\d+(?:\.\d)?)\s*(?:baths?|ba)\b", sub, re.I)     # "2 Beds / 2 Baths"
        sq = str((params.get("sqft_by_beds") or {}).get(_beds(sub), ""))   # hand-read from the plan image
        rows.append(HX._row(unit_or_floorplan_label=name, beds=_beds(sub), baths=ba.group(1) if ba else "", sqft=sq, base_rent=lo,
                            price_basis=("advertised_range" if hi > lo else "base") if ps else "",
                            availability="; ".join(x for x in [
                                head, "waitlist only (no unit open)" if wait else (_t(btn) if btn is not None else ""),
                                f"{term}-month lease" if term else "", f"move-in from {when}" if when else "",
                                "prices are the manager's current rent offers, subject to change (MRI ProspectConnect)",
                                params.get("note") or ""] if x),
                            layout_image_url=img, price_status="listed" if ps else "not_publicly_listed"))
    if not rows and root is not None:
        rows = [_no_listings("MRI ProspectConnect search loaded; no unit type offered today")]
    return rows


HX.EXTRACTORS.setdefault("mri_prospectconnect", mri_prospectconnect)


# ---------------------------------------------------------------------------------------------------------------------
# Local managers with one feed for a whole portfolio (UIUC, 2026-12-15). Each feed is read once per process and split by
# the manager's own property slug / street address. Opt-in by config; detect() does not propose them.
# | greenst_property_json | greenstrealty.com search page: <script class="property-info-json"> per property; params.slug |
# | ugroup_property_json  | University Group public property JSON (admin.ugroupcu.com wp-json); params.seo_url (list)    |
# | jsm_building_units    | jsmliving.com building page (Drupal): article.unit per plan, rent table per term              |
# | roland_unit_index     | roland-realty.com unit index (Webflow, 25 per page): one row per unit, params.address_match  |
# ---------------------------------------------------------------------------------------------------------------------
_FEED_CACHE, _FEED_LOCK = {}, _threading.Lock()


def _feed_once(key, fn, ttl=3600):
    with _FEED_LOCK:
        c = _FEED_CACHE.get(key)
        if not c or _time.time() - c[0] > ttl:
            c = _FEED_CACHE[key] = (_time.time(), fn())
        return c[1]


def _lo_hi(s):
    """'1650-1750' -> (1650.0, 1750.0); '1595' -> (1595.0, ''); '' / '0.00' / a figure under the rent floor -> ('', '')."""
    n = [_num_or_blank(x) for x in re.findall(r"[\d,]+(?:\.\d+)?", str(s or ""))]
    n = [x for x in n if x != ""]
    return (min(n), max(n) if max(n) > min(n) else "") if n else ("", "")


def _plan_row(label, beds, baths, sqft, lo, hi, avail, img="", promo=""):
    cc = HX.parse_concession(promo) if promo else ("", "")
    head = f"advertised range ${int(lo)}-${int(hi)}" if hi != "" else ""
    return HX._row(unit_or_floorplan_label=label, beds=beds, baths=baths, sqft=sqft, base_rent=lo,
                   price_basis=("advertised_range" if hi != "" else "base") if lo != "" else "",
                   concessions_raw=promo, concessions_type=cc[0], concessions_value=cc[1],
                   availability="; ".join(x for x in [head] + avail if x), layout_image_url=img,
                   price_status="listed" if lo != "" else "not_publicly_listed")


def greenst_property_json(url, params):
    """Green Street Realty (Champaign-Urbana): the student search page carries every property as JSON (250 on 2026-12-15),
    with fplans: title, beds ("studio", "5+"), baths, sqft ("390-410"), total_price ("1595" / "1650-1750", whole unit),
    availability ("August 2027", "Leased", "Available Now") and an album whose captions name the plan ("Plan A1").
    Rent is the whole-unit price. A leased plan keeps the price the page still shows, with "leased" in availability."""
    def load():
        h = HX.fetch("https://www.greenstrealty.com/properties/search/student")
        out = {}
        for x in re.findall(r'class="property-info-json">(.*?)</script>', h or "", re.S):
            p = json.loads(x)
            out[p["slug"]] = p
        if not out:
            raise ValueError("no property-info-json on the Green Street search page")
        return out
    feed = _feed_once("greenst", load)
    rows, seen = [], set()
    for slug in [params["slug"]] if isinstance(params["slug"], str) else params["slug"]:
        p = feed.get(slug)
        if not p:
            continue
        for f in p.get("fplans") or []:
            if re.search(r"roommate match", str(f.get("title") or ""), re.I):
                continue            # a bed in someone else's lease, not a plan
            b = str(f.get("beds") or "").lower()
            lo, hi = _lo_hi(f.get("total_price"))
            pb, _ = _lo_hi(f.get("price_per_bed"))
            try:   # total and per-bed price of one plan contradict each other (909 S Third: $22,600 and $650 x 4): no price
                clash = lo != "" and pb != "" and float(lo) > 2.5 * float(pb) * max(1.0, float(f.get("beds") or 1))
            except ValueError:
                clash = False
            clash_note = f"page prints ${lo} total and ${pb} per bed, which contradict each other" if clash else ""
            if clash:
                lo = hi = ""
            av = str(f.get("availability") or "").strip()
            img = next((a for a in f.get("album") or [] if re.search(r"\bplan\b|layout", str(a.get("caption") or ""), re.I)), None)
            pi = (params.get("plan_images") or {}).get(str(f.get("title") or "").strip())   # checked by eye, for uncaptioned albums
            img = img or ({"img": pi} if pi else None)
            sq = str(f.get("sqft") or "")
            m = re.match(r"\s*([\d,]{3,6})", sq)
            t = str(f.get("title") or "").strip() or (b + " Bedroom" if b.isdigit() else b.title())
            key = (t, b, f.get("baths"), lo, hi, sq)
            if key in seen:
                continue
            seen.add(key)
            mb = re.search(r"\b([5-9])\s*(?:bed|br)", t, re.I)
            rows.append(_plan_row(t, "0" if b == "studio" else b if b.isdigit() else (mb.group(1) if mb else "5"),
                                  re.sub(r"\.0$", "", str(f.get("baths") or "")), m.group(1).replace(",", "") if m else "", lo, hi,
                                  [clash_note, "leased (price as still shown on the page)" if re.search("leased", av, re.I) and lo != "" else
                                   "leased" if re.search("leased", av, re.I) else f"available {re.sub('(?i)^available ', '', av).replace('Now', 'now')}" if av else "",
                                   f"{sq} sq ft" if "-" in sq else ""],
                                  f"https://www.greenstrealty.com/image/{img['img']}/600" if img else ""))
    if not rows and any(s in feed for s in ([params["slug"]] if isinstance(params["slug"], str) else params["slug"])):
        rows = [_no_listings("property page is live; no floor plan is listed today")]
    return rows


_UG_AVAIL = {"58": "August 2027", "60": "January 2027", "62": "winter special", "63": "August 2027, individual leases",
             "12": "now", "64": "May/June 2027"}


def ugroup_property_json(url, params):
    """The University Group (Champaign-Urbana): the site's own property JSON. property_details.units is a bedroom code
    (beds + 1; 1 = studio), not a unit count; tot_price is the whole-unit rent, price_per_occupant the share. When both
    are equal on a plan of 2+ beds the price is per person (75 Armory). 0.00 = no price shown. available_now is a list of
    ids (names above; 51 = fully leased). floor_plan is an image under property_images/floor_plan/; params.not_plans lists
    the files that are photos, not drawings (checked by eye)."""
    def load():
        return {p["seo_url"]: p for p in json.loads(HX.fetch("https://admin.ugroupcu.com/wp-json/custom/v1/getallproperties"))["properties"]}
    feed = _feed_once("ugroup", load)
    rows, seen, hit = [], set(), False
    for s in [params["seo_url"]] if isinstance(params["seo_url"], str) else params["seo_url"]:
        p = feed.get(s)
        hit = hit or bool(p)
        for d in (p or {}).get("property_details") or []:
            code = str(d.get("units") or "")
            t = " ".join(str(d.get("title") or "").split())
            beds = str(int(code) - 1) if code.isdigit() and int(code) > 0 else _beds(t)
            lo, _ = _lo_hi(d.get("tot_price"))
            pp, _ = _lo_hi(d.get("price_per_occupant"))
            ids = [x for x in str(d.get("available_now") or "").split(",") if x]
            leased = ids == ["51"] or str(d.get("leased")) == "1"
            per_person = lo != "" and pp == lo and beds.isdigit() and int(beds) > 1
            key = (t, beds, lo)
            if not t or key in seen:
                continue
            seen.add(key)
            fp = str(d.get("floor_plan") or "")
            note = " ".join(_html.unescape(re.sub(r"<[^>]+>", " ", str(d.get("unit_comments") or ""))).split())
            promo = note if re.search(r"free|\boff\b|special|waive|gift|reduced", note, re.I) else ""
            names = [_UG_AVAIL[x] for x in ids if x in _UG_AVAIL]
            rows.append(_plan_row(t, beds, str(d.get("bathrooms") or ""), _sqft(t + " " + note), lo, "",
                                  ["per person" if per_person else "", "leased" if leased else "available " + ", ".join(names) if names else ""],
                                  "https://admin.ugroupcu.com/property_images/floor_plan/" + fp.replace(" ", "%20") if fp and fp not in (params.get("not_plans") or []) else "", promo[:200]))
    return rows or ([_no_listings("property page is live; no unit type is listed today")] if hit else [])


def jsm_building_units(url, params):
    """JSM Living (Champaign-Urbana) building page: article.unit.teaser per plan ("1 Beds, 1 Baths, Floorplan C"), a rent
    table (Available / Rent or Rent/Bed + Rent/Unit / Utility Fee) with one row per term, or "No availabile units"; gallery file names
    without a "Unit 102-large" photo pattern are the plan drawings. Rent is per unit.
      params.archived_rents  {date, source, plans: [{beds, baths, plan, lo, hi, per: person|unit}]}: last rents of plans the live page
                             shows as leased. A plan with any live term ignores them."""
    import lxml.html
    from urllib.parse import urljoin
    root = lxml.html.fromstring(HX.fetch(url))
    rows, seen, live = [], set(), set()
    arc = params.get("archived_rents") or {}
    left = list(arc.get("plans") or [])

    def _was(q, label, beds, baths, img=""):
        n = lambda v: f"{v:,.0f}" if float(v).is_integer() else f"{v:,.2f}"
        money = f"${n(q['lo'])}" + (f"-${n(q['hi'])}" if q["hi"] != "" else "")
        rng = f"advertised range ${int(q['lo'])}-${int(q['hi'])}; " if q["hi"] != "" else ""
        r = _plan_row(label, beds, baths, "", q["lo"], q["hi"], [], img)
        r["availability"] = f"Leased, was {money} per {q['per']} on {arc['date']} ({rng}source: archived copy of the manager's page, {arc['source'].split('/https')[0]})"
        r["price_status"] = "not_publicly_listed"
        return r
    for a in root.xpath("//article[contains(@class,'unit') and contains(@class,'teaser')]"):
        t = _t(_first(a, ".//h2"))
        m = re.match(r"(Studio|\d+)\s*(?:Beds?)?,\s*([\d.]+)\s*Baths?(?:,\s*(.*))?", t, re.I)
        beds = _bed_norm(m.group(1)) if m else _beds(t)
        img = _first(a, ".//*[contains(@class,'main-gallery-image')]/@href") or ""
        img = urljoin(url, img) if re.search(r"plan|\d\s*-?BR|COLOR|layout|FP", img) and not re.search(r"1500x1000", img) else ""
        terms = []
        for tb in a.xpath(".//table"):
            hd = [_t(x).lower() for x in tb.xpath(".//tr/th")]
            for tr in tb.xpath(".//tr[td]"):
                c = dict(zip(hd, [_t(x) for x in tr.xpath("./td")]))
                if not c:           # "No availabile units." spans the table
                    continue
                lo, hi = _lo_hi(c.get("rent/unit") or c.get("rent"))
                terms.append((c.get("available", ""), lo, hi, c.get("unit utility fee") or c.get("utility fee") or ""))
        bb = (str(beds), str(m.group(2)) if m else "")
        if terms:
            live.add(bb)
        old = next((q for q in left if (q["beds"], q["baths"]) == bb and m and re.sub(r"^floorplan\s*", "", m.group(3) or "", flags=re.I).lower() == q["plan"].lower()), None)
        if old:
            left.remove(old)
            if not terms:
                rows.append(_was(old, t, beds, m.group(2), img))
                continue
        for av, lo, hi, fee in terms or [("", "", "", "")]:
            key = (t, av, lo)
            if key in seen:
                continue
            seen.add(key)
            rows.append(_plan_row(t, beds, m.group(2) if m else "", "", lo, hi,
                                  [f"available {av}" if av else "no available units", f"plus {fee} unit utility fee" if fee else ""], img))
    if rows:      # an archived plan the live page no longer names, unless that bed / bath type is open again
        rows += [_was(q, f"{q['beds']} Beds, {q['baths']} Baths, Floorplan {q['plan']}", q["beds"], q["baths"]) for q in left if (q["beds"], q["baths"]) not in live]
    return rows


def roland_unit_index(url, params):
    """Roland Realty unit index (Webflow list, ?<hash>_page=N): address-unit, beds, baths, rent per month for the fall term
    and an availability flag. One listed_unit row per unit available for fall; a unit not available for fall keeps no
    price. Units of one building are matched by params.address_match (street prefixes as the site writes them)."""
    import lxml.html
    from urllib.parse import urljoin

    def load():
        out, u, n = [], url, 0
        while u and n < 40:
            n += 1
            h = HX.fetch(u)
            root = lxml.html.fromstring(h)
            for c in root.xpath("//div[contains(@class,'collection-item-unit-listing')]"):
                g = lambda cls: _t(_first(c, f".//*[{_cls(cls)}]"))
                out.append({"name": g("fs-name"), "beds": g("bedrooms-db-label"), "baths": g("bathrooms-db-label"),
                            "str": g("fs_bed-string"), "rent": g("fs_rent-fall"), "avail": g("fs-available"),
                            "special": g("leasing-special-a-box")})
            nx = _first(root, "//a[contains(@class,'w-pagination-next')]/@href")
            u = urljoin(u, nx) if nx else None
            _time.sleep(0.7)
        if not out:
            raise ValueError("no unit cards on the Roland index")
        return out
    rows, seen, n = [], set(), 0
    for x in _feed_once("roland", load):
        nm = x["name"]
        street = re.sub(r"\s*-\s*\S+$", "", nm)
        if not any(_addr_norm(street) == _addr_norm(m) for m in params["address_match"]):
            continue
        n += 1
        beds = "0" if re.search("studio", x["str"], re.I) else x["beds"]
        ok = x["avail"].lower() == "true"
        lo, _ = _lo_hi(x["rent"])
        if nm in seen:
            continue
        seen.add(nm)
        if ok:
            r = _plan_row("#" + nm.rsplit("-", 1)[1] if "-" in nm else nm, beds, x["baths"], "", lo, "",
                          ["listed unit (price for this unit only)", "available for fall"])
            r["price_basis"] = "listed_unit" if lo != "" else ""
            rows.append(r)
        elif params.get("keep_unavailable_rent") and lo != "":
            r = _plan_row("#" + nm.rsplit("-", 1)[1] if "-" in nm else nm, beds, x["baths"], "", lo, "",
                          ["listed unit (price for this unit only)", params["keep_unavailable_rent"]])
            r["price_basis"] = "listed_unit"
            rows.append(r)
    return rows or ([_no_listings(f"{n} units on the manager's index; none is marked available for fall today")] if n else [])


for _f in (greenst_property_json, ugroup_property_json, jsm_building_units, roland_unit_index):
    HX.EXTRACTORS.setdefault(_f.__name__, _f)


_CURL_CACHE, _CURL_LOCK = {}, _threading.Lock()


def _curl(u, pause_s=0.3):
    """Plain `curl` GET (curl's own User-Agent), cached per process and serialized: some WordPress hosts answer Python's
    urllib with 403 whatever the headers say but serve curl (granitestudentliving.com, Purdue 2026-12-15)."""
    with _CURL_LOCK:
        if u not in _CURL_CACHE:
            r = _sp.run(["curl", "-sSfL", "--compressed", "--max-time", "45", u], capture_output=True, text=True, errors="replace")
            if r.returncode:
                raise RuntimeError(f"curl {r.returncode} {u}: {(r.stderr or '').strip()[:80]}")
            _CURL_CACHE[u] = r.stdout
            _time.sleep(pause_s)
        return _CURL_CACHE[u]


def sitemap_unit_pages(url, params):
    """A manager that publishes one page per unit / layout (Granite Student Living, Purdue 2026-12-15): unit URLs are read
    from the sitemap on every run, so new units appear and leased ones go without a pin edit.
      params.sitemap       sitemap URL(s) listing the unit pages
      params.slug_match    regex on the URL slug that selects this building's pages
      params.urls          extra unit pages whose slug does not name the building
      params.address_match street prefixes; a page whose printed address is another building is dropped
      params.per_bed       regex on the title / description; a match notes the rent as per bedroom
      params.plan_images   ids (URL substrings) of images seen by eye to be plan drawings: the first one on the page is the
                           row's plan. The page gallery mixes plans with photos under identical markup, so nothing is guessed
    Page text: '<title>' '<address>, <City>, ST zip' '2 Beds, 1 Bath • 980 sq. ft. • Available 08/06/2027' '$1,300'.
    One listed_unit row per page; 'Call for Pricing' gives a row with no price."""
    import html as _html
    sm = params.get("sitemap") or []
    locs = [x for s in ([sm] if isinstance(sm, str) else sm) for x in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", _curl(s))]
    urls = [u for u in locs if params.get("slug_match") and re.search(params["slug_match"], u.rstrip("/").rsplit("/", 1)[-1], re.I)]
    urls = list(dict.fromkeys(urls + [u for u in params.get("urls") or [] if not locs or u in locs]))
    rows, errs = [], []
    for u in urls:
        try:
            h = _curl(u)
        except Exception as e:
            errs.append(str(e)[:60])
            continue
        plan = next((x for x in re.findall(r'<img[^>]+src="([^"]+)"', h) if any(i in x for i in params.get("plan_images") or [])), "")
        h = re.sub(r"<(script|style|noscript)\b.*?</\1>", " ", h, flags=re.S | re.I)
        L = [" ".join(_html.unescape(x).split()) for x in re.sub(r"<[^>]+>", "\n", h).split("\n")]
        L = [x for x in L if x]
        i = next((j for j, x in enumerate(L) if re.match(r"(?:\d+ Beds?|Studio), [\d.]+ Baths?\b.*Available", x)), None)
        if i is None or i < 2:
            continue
        title, addr, facts = L[i - 2], L[i - 1], L[i]
        if params.get("address_match") and not _addr_matches(addr, params["address_match"]):
            continue
        pm = re.match(r"\$([\d,]+)", L[i + 1] if i + 1 < len(L) else "")
        price = _num_or_blank(pm.group(1)) if pm else ""
        fm = re.match(r"(?:(\d+) Beds?|Studio), ([\d.]+) Baths?(?: • ([\d,]+) sq\. ft\.)? • Available (.+)", facts)
        if not fm:
            continue
        body = " ".join([title] + L[i + 2:i + 12])
        studio = not fm.group(1) or re.search(r"\bstudio\b", title, re.I)
        perbed = params.get("per_bed") and re.search(params["per_bed"], body, re.I)
        rows.append(HX._row(unit_or_floorplan_label=title, beds="0" if studio else fm.group(1), baths=fm.group(2),
                            sqft=(fm.group(3) or "").replace(",", ""), base_rent=price,
                            price_basis="listed_unit" if price != "" else "", layout_image_url=plan,
                            availability="; ".join(x for x in ["listed unit (price for this unit only)", f"available {fm.group(4)}",
                                                                "rent is per bedroom (individual lease)" if perbed else "",
                                                                params.get("note") or ""] if x),
                            price_status="listed" if price != "" else "not_publicly_listed"))
    if not rows and errs:
        raise RuntimeError("; ".join(errs[:3]))
    return rows or [_no_listings(f"manager sitemap loaded ({len(locs)} unit pages); none is for this building today")]


HX.EXTRACTORS.setdefault("sitemap_unit_pages", sitemap_unit_pages)


def appfolio_plan_ads(url, params):
    """AppFolio listings page of a manager that advertises unit TYPES, not single units (Smile Student Living,
    fairlawn.appfolio.com, UIUC 2026-12-15): several cards share one bare street address ("615 S Wright" x6), so
    appfolio_units, which keeps one card per address, loses all but the first. One row per card here, labelled by
    bed / bath (plus the unit when the address has one). Rent may be a range ("$1,308 - $1,630", lease-length tiers).
      params.address_match  street prefixes (as appfolio_units); params.city  the card's address must name it
      params.per_person     the manager leases by the bed ("Prices displayed are for individual leases"): 2+ bed cards
                            are noted "per person"
      params.unit_cards     True = cards are single units: price_basis listed_unit
      params.address_anywhere  the address may stand after a building name or inside a list of addresses
      params.pages          read this many pages (/listings, /listings/listings?page=2 ...); AppFolio prints 300 cards a page
      params.per_person_title  "Individual Leases" / "Roommate Matching" in an ad's title marks it per person"""
    import lxml.html
    page = url.rstrip("/")
    page = page if page.endswith("/listings") else page + "/listings"
    h = HX.fetch(page)
    root = lxml.html.fromstring(h)
    roots = [root]
    for pg in range(2, int(params.get("pages") or 1) + 1):      # params.pages: AppFolio prints 300 cards a page (fairlawn: 350 cards)
        try:
            more = HX.fetch(page + f"/listings?page={pg}")
        except Exception:      # noqa: BLE001 - a missing later page must not lose the first one
            break
        r2 = lxml.html.fromstring(more) if (more or "").strip() else None
        if r2 is None or not r2.xpath(f"//div[{_cls('listing-item')}]"):
            break
        roots.append(r2)
    rows, seen, n = [], set(), 0
    for c in [x for rt in roots for x in rt.xpath(f"//div[{_cls('listing-item')}]")]:
        addr = _t(_first(c, f".//*[{_cls('js-listing-address')}]"))
        n += 1
        hit = _addr_matches(addr, params.get("address_match"))
        if not hit and params.get("address_anywhere") and addr:   # "Rally Apts, 303 E. Clark St." / "701-703 Hollycrest, 702 Crescent, 2003 W John"
            hit = any(_addr_matches(part.strip(), params.get("address_match")) for part in addr.split(","))
        if not addr or not hit:
            continue
        if params.get("city") and params["city"].lower() not in addr.lower():
            continue
        facts = {_t(_first(d, ".//dt")).lower(): _t(_first(d, ".//dd")) for d in c.xpath(f".//div[{_cls('detail-box__item')}]")}
        rent = facts.get("rent") or facts.get("bed rent") or ""
        lo, hi = _lo_hi(rent)
        bb, title = facts.get("bed / bath", ""), _t(_first(c, f".//*[{_cls('js-listing-title')}]"))
        beds, baths = ("0" if re.search("studio", bb, re.I) else _beds(bb)), _baths(bb)
        m = re.search(r"#\S+", _addr_label(addr))
        label = " / ".join(x for x in ["Studio" if beds == "0" else f"{beds} Bed" if beds else "", f"{baths} Bath" if baths else ""] if x) or title[:60]
        label = (f"{m.group(0)} — " if m else "") + label
        sq, av = facts.get("square feet", "").replace(",", ""), facts.get("available", "")
        key = (label, sq, lo, hi, av)
        if key in seen:
            continue
        seen.add(key)
        promo = title if re.search(r"free|\boff\b|special|discount|gift card|price drop", title, re.I) else ""
        pp = (params.get("per_person") or (params.get("per_person_title") and re.search(r"individual (?:bed|leas)|roommate", title, re.I))) and beds.isdigit() and int(beds) > 1
        r = _plan_row(label, beds, baths, sq, lo, hi, ["per person (individual lease)" if pp else "",
                      "listed unit (price for this unit only)" if params.get("unit_cards") else "", f"available {av}" if av else ""], "", promo[:200])
        if params.get("unit_cards") and lo != "":
            r["price_basis"] = "listed_unit"
        rows.append(r)
    return rows or ([_no_listings(f"manager listings page loaded ({n} cards); none is for this building today")] if n else [])


HX.EXTRACTORS.setdefault("appfolio_plan_ads", appfolio_plan_ads)


def feed_plus_page(url, params):
    """A manager whose live rents sit in a portal feed while the building page only lists layouts as "Leased" (Ramshaw AppFolio,
    Moisson Buildium, UIUC 2026-12-15). Feed rows first, then the page's unpriced layouts with another bed / bath count.
      params.feed / params.page  {"backend", "url", "params"} of any reader"""
    def run(q):
        return HX.EXTRACTORS[q["backend"]](q["url"], q.get("params") or {}) or []
    feed = [r for r in run(params["feed"]) if r.get("base_rent") not in ("", None)]
    num = lambda v: float(v) if re.fullmatch(r"[\d.]+", str(v)) else 0.0 if str(v).lower() == "studio" else str(v)
    try:
        page = run(params["page"])
    except Exception:      # noqa: BLE001 - a live rent must survive a dead building page
        if not feed:
            raise
        page = []
    def bb(r):
        t = re.search(r"\b(studio|\d)(?: bed|\b)", str(r["unit_or_floorplan_label"]), re.I)
        return num(r.get("beds") or (t.group(1) if t else "")), num(r.get("baths"))
    have = {bb(r) for r in feed}
    more = [r for r in page if bb(r) not in have]
    if feed:
        more = [r for r in more if not str(r["unit_or_floorplan_label"]).startswith("(")]
    return feed + more


HX.EXTRACTORS.setdefault("feed_plus_page", feed_plus_page)

# iHomefinder IDX rental report of a local brokerage (Dawn Realty Gainesville, UF 2026-12-15)
_IHF_FEED = {}
_IHF_LOCK = _threading.Lock()


def _ihf_feed(url, max_pages=40, delay_s=1.0):
    """Every card of a paged iHomefinder report (`/listing-report/Rental/<id>/?pg=N`, 24 cards a page), read once per
    process. The pager has no last-page number and a page past the end repeats page 1, so the scan stops at the first
    page that brings no new listing number. A page that fails twice raises."""
    import lxml.html
    base = re.sub(r"[?&]pg=\d+", "", url).rstrip("?&")
    with _IHF_LOCK:
        hit = _IHF_FEED.get(base)
        if hit and _time.time() - hit[0] < _SIERRA_TTL_S:
            return hit[1]
        cards, seen = [], set()
        for pg in range(1, max_pages + 1):
            for attempt in (0, 1):
                try:
                    h = HX.fetch(f"{base}?pg={pg}")
                    break
                except Exception:
                    if attempt:
                        raise
                    _time.sleep(5)
            new = 0
            root = lxml.html.fromstring(h) if (h or "").strip() else None
            for c in root.xpath("//div[@data-ihf-listing-number]") if root is not None else []:
                mls = c.get("data-ihf-listing-number")
                if mls in seen:
                    continue
                seen.add(mls)
                new += 1
                info = {}
                for d in c.xpath(".//div[contains(@class,'ihf-grid-result-basic-info-item')]"):
                    m = re.match(r"([\d.,]+)(?:\s*\|\s*(\d+))?\s*(Beds?|Baths?|SqFt)", _t(d), re.I)
                    if m:
                        info[m.group(3).lower().rstrip("s")] = (m.group(1).replace(",", ""), m.group(2) or "")
                cards.append({"addr": c.get("data-ihf-listing-address") or "", "price": c.get("data-ihf-listing-price") or "",
                              "rental": "(rental)" in _t(_first(c, f".//*[{_cls('ihf-grid-result-price')}]")).lower(),
                              "info": info, "mls": mls, "pg": pg})
            if not new:
                break
            _time.sleep(delay_s)
        _IHF_FEED[base] = (_time.time(), cards)
        return cards


def ihf_idx_feed(url, params):
    """iHomefinder rental report (MLS rentals of every brokerage in the county), split by params.address_match (street
    prefixes, as sierra_idx_feed). Only cards marked "(Rental)". One listed_unit row per MLS unit; a half bath is the
    second number of "2 | 1". Opt-in by config; no match -> one "(no active listings)" row."""
    cards = _ihf_feed(url, int(params.get("max_pages") or 40))
    rows = []
    for c in cards:
        if not c["rental"] or not _addr_matches(c["addr"], params.get("address_match")):
            continue
        full, half = c["info"].get("bath", ("", ""))
        price = _num_or_blank(c["price"])
        rows.append(HX._row(unit_or_floorplan_label=_addr_label(c["addr"]), beds=c["info"].get("bed", ("",))[0],
                            baths=f"{full}.5" if half and half != "0" else full, sqft=c["info"].get("sqft", ("",))[0],
                            base_rent=price, price_basis="listed_unit" if price != "" else "",
                            availability="; ".join(x for x in ["listed unit (price for this unit only)", f"MLS {c['mls']}",
                                                                params.get("note") or ""] if x),
                            price_status="listed" if price != "" else "not_publicly_listed"))
    if not rows and cards:
        rows = [_no_listings(f"realtor feed loaded ({len(cards)} cards); no unit of this building is listed for rent today")]
    return rows


HX.EXTRACTORS.setdefault("ihf_idx_feed", ihf_idx_feed)

def buildium_public(url, params):
    """Buildium's newer public site (<manager>.managebuilding.com/Resident/public/rentals, UF 2026-12-15): one
    a.featured-listing card per vacant unit with data-rent / data-bedrooms / data-square-feet. buildium_search reads the
    older ApartmentSearch.aspx page, which is empty on these portals. Titles spell the direction out ("2635 Southwest
    35th Place - 201"), so both sides are shortened before params.address_match (street prefixes) is compared.
    One listed_unit row per unit; no match -> one "(no active listings)" row. Opt-in by config."""
    import lxml.html
    def short(s):
        s = _addr_norm(s)
        for a, b in (("southwest", "sw"), ("northwest", "nw"), ("southeast", "se"), ("northeast", "ne"), ("terrace", "ter"),
                     ("place", "pl"), ("court", "ct"), ("circle", "cir")):
            s = re.sub(rf"\b{a}\b", b, s)
        return s
    h = HX.fetch(re.match(r"https?://[^/]+", url).group(0) + "/Resident/public/rentals")
    cards = lxml.html.fromstring(h).xpath(f"//a[{_cls('featured-listing')}]")
    match, rows = [short(m) for m in params.get("address_match") or []], []
    for c in cards:
        title = _t(_first(c, f".//*[{_cls('featured-listing__title')}]"))
        a = short(title)
        if match and not any(a == m or re.match(re.escape(m) + r"[\s#-]", a) for m in match):
            continue
        feat = _t(_first(c, f".//*[{_cls('featured-listing__features')}]"))
        bt, avail = re.search(r"([\d.]+)\s*Bath", feat), _t(_first(c, f".//*[{_cls('featured-listing__availability')}]"))
        price = _num_or_blank(c.get("data-rent") or "")
        sq = c.get("data-square-feet") or ""
        for x, y in (("Southwest", "SW"), ("Northwest", "NW"), ("Southeast", "SE"), ("Northeast", "NE")):
            title = re.sub(rf"\b{x}\b", y, title)
        title = re.sub(r"\s*-\s*(?:UNIT\s*)?([A-Z]?\d+[A-Z]?|[A-Z])$", r" #\1", title, flags=re.I)   # same unit key as the other feeds
        rows.append(HX._row(unit_or_floorplan_label=title, beds="0" if re.search("studio", feat, re.I) else c.get("data-bedrooms") or "",
                            baths=bt.group(1) if bt else "", sqft="" if sq == "0" else sq, base_rent=price,
                            price_basis="listed_unit" if price != "" else "",
                            availability="; ".join(x for x in ["listed unit (price for this unit only)", avail, params.get("note") or ""] if x),
                            price_status="listed" if price != "" else "not_publicly_listed"))
    if not rows and (cards or "rentals-filter" in (h or "")):
        rows = [_no_listings(f"manager listings page loaded ({len(cards)} units); no unit of this building is listed today")]
    return rows


HX.EXTRACTORS.setdefault("buildium_public", buildium_public)

def entrata_space_cards(url, params):
    """Entrata `/student/` page in the card layout with `span.unit-title-text` + `span.unit-bed-bath` + "N Space Option(s)
    Available" (Old Row at Ivy House / Eastwood / Ansley's Way / on 12th, UF 2026-12-15). entrata_pp glues the card text
    into the plan name and repeats every plan three times (grid, list, carousel) with blank beds. One row per
    data-floorplan-id: name, beds, baths, sqft, rent, lease term, plan image. The rent is for one space option; where the
    site states the basis put it in params.note. Plain HTTP, rendered page when the cards are missing."""
    import lxml.html
    def parse(h):
        root, out, order = lxml.html.fromstring(h or "<p/>"), {}, []
        for t in root.xpath(f"//*[{_cls('unit-title-text')}]"):
            a = next(iter(t.xpath("ancestor-or-self::*[@data-floorplan-id][1]")), None)
            box = next((x for x in t.iterancestors() if x.xpath(f".//*[{_cls('unit-bed-bath')}]") and x.xpath(f".//*[{_cls('unit-price')}]")), None)
            if a is None or box is None or len(set(box.xpath(".//@data-floorplan-id"))) != 1:
                continue
            fid, up = a.get("data-floorplan-id"), box
            while up.getparent() is not None and not up.xpath(".//img[contains(@src,'entrata.com')]"):
                if len(set(up.getparent().xpath(".//@data-floorplan-id"))) != 1:
                    break
                up = up.getparent()
            bb, price = _t(_first(box, f".//*[{_cls('unit-bed-bath')}]")), _t(_first(box, f".//*[{_cls('unit-price')}]"))
            if fid not in out:
                out[fid] = {}
                order.append(fid)
            new = {"name": _t(t), "bb": bb, "price": price, "term": _t(_first(box, f".//*[{_cls('lease-term-name')}]")),
                   "space": _t(_first(box, f".//*[{_cls('unit-floor-plan-count')}]")),
                   "img": next((i for i in up.xpath(".//img[contains(@src,'entrata.com')]/@src")), "")}
            out[fid].update({k: v for k, v in new.items() if v and not out[fid].get(k)})
        return [out[f] for f in order]
    cards = parse(_fetch_or_render(url, "unit-title-text"))
    rows = []
    for c in cards:
        bb, (lo, hi) = c.get("bb", ""), _lo_hi(c.get("price", ""))
        m = re.search(r"([\d,]+)\+?\s*SqFt", bb)
        rows.append(_plan_row(c["name"], "0" if re.search("studio", bb + " " + c["name"], re.I) else _beds(bb), _baths(bb),
                              m.group(1).replace(",", "") if m else "", lo, hi,
                              [c.get("term", ""), c.get("space", ""), params.get("note") or ""], c.get("img", "")))
    return rows


HX.EXTRACTORS.setdefault("entrata_space_cards", entrata_space_cards)

def filtered_source(url, params):
    """One building's plans out of a portal that mixes sister buildings (The Row on 5th and on 7th share one Entrata
    portal; plan names start "R5-" / "R7-", UF 2026-12-15). Runs params.backend (DOM or HTTP) on url with
    params.source_params and keeps the rows whose label matches the regex params.label_match. Opt-in by config."""
    import listing_adapters as LA
    r = LA._run({"backend": params["backend"], "url": url, "params": params.get("source_params") or {}})
    rows, status = r if isinstance(r, tuple) else (r, "")
    if not rows:
        raise RuntimeError(f"{params['backend']}: {status or 'no rows'}")
    out = []
    for x in rows:
        lab = x.get("unit_or_floorplan_label") or ""
        if params.get("label_sub"):      # opt-in (UW 2026-12-15): a feed that prints its JSON as the plan name; [regex, replacement]
            lab = re.sub(params["label_sub"][0], params["label_sub"][1], lab).strip()
            x = dict(x, unit_or_floorplan_label=lab)
        if not re.search(params.get("label_match") or "", lab):
            continue
        x = dict(x)
        for rx, n in (params.get("label_beds") or {}).items():      # the page prints no bed count: {"^B": "2"}
            if not str(x.get("beds") or "").strip() and re.search(rx, lab):
                x["beds"] = n
        if params.get("sold_out_label") and re.search(params["sold_out_label"], lab, re.I):   # ribbon glued to the plan name
            lab = re.sub(params["sold_out_label"], "", lab, flags=re.I).strip(" -")
            x["availability"] = "; ".join(v for v in ["sold out", re.sub(r"^Available\b[\s—-]*", "", x.get("availability") or "")] if v)
        x["unit_or_floorplan_label"] = lab
        out.append(x)
    if not out and params.get("empty_label"):
        out = [_no_listings(params["empty_label"])]
    return out


HX.EXTRACTORS.setdefault("filtered_source", filtered_source)


_POLITE = {}


def _polite_fetch(url, delay_s):
    """HTTP fetch that honours a host's robots.txt Crawl-delay inside one run (refresh_listings already reads one host in order)."""
    import time
    from urllib.parse import urlparse
    _polite_wait(url, delay_s)
    try:
        return HX.fetch(url)
    finally:
        _POLITE[urlparse(url).hostname] = time.time()


def _polite_wait(url, delay_s):
    import time
    from urllib.parse import urlparse
    h = urlparse(url).hostname
    wait = delay_s - (time.time() - _POLITE.get(h, 0))
    if wait > 0:
        time.sleep(wait)
    _POLITE[h] = time.time()


def arpm_floor_table(url, params):
    """Associated Realty Property Management (arpm.com, State College, Penn State 2026-12-15): every building page has one
    table.property-floorplan-table: Floorplan, Beds, Bath, Rent, Type (furnished), Availability (Available / Rented), Max Occupancy, for the
    school year named in the page's "Available for 2027 - 2028" line. The company prices per unit ("PER UNIT not per person" on its price
    list). A rented plan keeps the rent the page still prints, with "leased" in availability. params.urls = several pages for one
    building (321 / 327 / 333 S Atherton). params.plan_images = [[regex on the Floorplan cell, image URL], ...], first match wins: the page
    shows its plan drawings in the gallery, not in the table; matched by eye. robots.txt asks for 10 s between pages."""
    import lxml.html
    rows, seen, live = [], set(), False
    for u in params.get("urls") or [url]:
        h = _polite_fetch(u, 10)
        root = lxml.html.fromstring(h)
        live = live or "arpm" in h.lower()
        year = re.search(r"(Available|Fully Rented|Rented) for (\d{4}) ?[-–] ?(\d{4})", _t(root))
        for tr in root.xpath(f"//table[{_cls('property-floorplan-table')}]//tbody/tr"):
            c = [_t(x) for x in tr.xpath("./td")]
            if len(c) < 6:
                continue
            c += [""] * (7 - len(c))
            lo, hi = _lo_hi(c[3])
            eff = re.search(r"eff|studio", c[0] + " " + c[1], re.I)
            beds = "0" if eff else (re.search(r"[1-9]", c[1]) or re.match(r"([1-9])(?= ?BR)", c[0]) or [""])[0]
            per = "per person" if re.search(r"\broom\b|room?mate|roomate", c[0], re.I) else ""
            tag = (u.rstrip("/").rsplit("/", 1)[1].replace("-", " ") + " — ") if len(params.get("urls") or []) > 1 else ""
            label = tag + " / ".join(x for x in [c[0], f"{c[2]} Bath" if c[2] else "", c[4]] if x)
            key = (label, lo, hi)
            if key in seen:
                continue
            seen.add(key)
            rented = re.search(r"rented|leased", c[5], re.I)
            av = ("leased (price as still shown on the page)" if lo != "" else "leased") if rented else c[5].lower()
            rows.append(_plan_row(label, beds, re.sub(r"[^\d.]", "", c[2]), "", lo, hi,
                                  [av, f"{year.group(2)}-{year.group(3)} rent" if year else "", per, f"max occupancy {c[6]}" if c[6] else ""],
                                  next((i for m, i in params.get("plan_images") or [] if re.search(m, c[0], re.I)), "")))
    if not rows and live:
        rows = [_no_listings("building page is live; it prints no floor plan table")]
    return rows


HX.EXTRACTORS.setdefault("arpm_floor_table", arpm_floor_table)


def aptstore_catalog(url, params):
    """The Apartment Store (apartmentstore.com, State College, Penn State 2026-12-15): the list page
    /locations/state-college/?s_market=state-college carries the whole catalog as JSON objects {"postId", "post_name", "floorplans":
    [{title, bedrooms, bathrooms, image, leases: [{lease_name, details: [{price, occ}], fully_rented}]}]}. robots.txt asks for 600 s between
    requests, so the page is read ONCE per run and shared by every building (params.post_name, one name or several).
    "Rates listed are per person": the same plan is priced for 1, 2, 3 ... people. Price kept: the one-person ("Private Apt") figure, which is
    the whole apartment; a plan with no one-person figure keeps the per-person price at one person per bedroom, noted "per person". A
    single figure of $1,800+ for a fixed household ("3 people": 2050) is the whole unit. Full school-year lease first, else the first lease."""
    def load():
        h = _polite_fetch("https://www.apartmentstore.com/locations/state-college/?s_market=state-college", 600)
        dec, out = json.JSONDecoder(), {}
        for m in re.finditer(r'\{"postId":\d+,"post_title"', h or ""):
            o, _ = dec.raw_decode(h[m.start():])
            out[o["post_name"]] = o
        if not out:
            raise ValueError("no catalog JSON on the Apartment Store list page")
        return out
    feed = _feed_once("aptstore", load)
    names = [params["post_name"]] if isinstance(params["post_name"], str) else params["post_name"]
    rows, seen = [], set()
    for n in names:
        for f in (feed.get(n) or {}).get("floorplans") or []:
            leases = sorted(f.get("leases") or [], key=lambda x: "full-year" not in (x.get("lease_name") or ""))
            L = leases[0] if leases else {}
            det = {}
            for d in L.get("details") or []:
                if str(d.get("occ") or "").isdigit() and _num_or_blank(str(d.get("price") or "")) != "":
                    det[int(d["occ"])] = _num_or_blank(str(d["price"]))
            b = str(f.get("bedrooms") or "").strip()
            beds = "0" if re.search(r"studio", f.get("title") or "", re.I) else (re.search(r"^\d", b) or [""])[0]
            word = re.match(r"\s*(one|two|three|four|five|six)\s+bed", f.get("title") or "", re.I)   # the code says 2 for a "Three Bedroom"
            if word:
                beds = str(["one", "two", "three", "four", "five", "six"].index(word.group(1).lower()) + 1)
            lo, note = "", ""
            if 1 in det:
                lo, note = det[1], "whole apartment" + (f"; ${int(det[max(det)])} each with {max(det)} people" if len(det) > 1 else "")  # not "per person": basis() would store it per_bed
            elif len(det) == 1 and next(iter(det.values())) >= 1800:
                o, lo = next(iter(det.items()))
                note = f"whole apartment, {o} people"
            elif det:
                o = int(beds) if beds.isdigit() and int(beds) in det else min(det)
                lo, note = det[o], f"per person with {o} people"
            title = re.sub(r"\s+", " ", f.get("title") or "").strip()
            key = (n, title, f.get("bathrooms"), lo)
            if key in seen:
                continue
            seen.add(key)
            img = f.get("image") or ""
            img = "" if re.search(r"coming_soon|[-_]ext\b|[-_]ext[-_.]|rented|bedroom-\d", img, re.I) or not img.startswith("http") else re.sub(r"[?&]resize=[^&]*", "", img).replace("&ssl=1", "").replace("?ssl=1", "")
            rows.append(_plan_row(title, beds, re.sub(r"[^\d.]", "", str(f.get("bathrooms") or "")), "", lo, "",
                                  [("leased (price as still shown on the page)" if lo != "" else "leased") if L.get("fully_rented") else "available" if lo != "" else "",
                                   f"{L.get('lease_title') or ''} lease".strip() if L.get("lease_title") else "", note], img))
    if not rows and any(n in feed for n in names):
        rows = [_no_listings("building is in the manager's catalog; no floor plan is listed today")]
    return rows


HX.EXTRACTORS.setdefault("aptstore_catalog", aptstore_catalog)


def rentmanager_units(url, params):
    """RentManager unit search (Campus Community Management, ccmleasing.com, Michigan State 2026-12-15): the site's property-listings
    page is filled by {corpid}.ua.rentmanager.com/search_result, 10 units a page ("Page 3 of 46"), each with address + "#unit",
    "Available: Yes / No", bedrooms, bathrooms and "First Month's Rent". The feed is read once per run and shared by every building
    (params.corpid, params.orderby, params.address_match = street prefixes as the feed prints them, no direction or suffix: "241 Louis").
    Same beds / baths / rent / availability -> one listed_unit row. A unit marked No keeps the printed rent with "not available now".
    $0.00 is no rent. Opt-in by pin."""
    import html as _html
    corp, order = params["corpid"], params.get("orderby") or "aunituserdef_street%20name"

    def load():
        base = (f"https://{corp}.ua.rentmanager.com/search_result?command=search_result&template=default&page={{p}}&start={{s}}"
                f"&corpid={corp}&mode=javascript&locations=1&orderby={order}")
        out, n, p = [], 1, 1
        clean = lambda x: " ".join(_html.unescape(re.sub(r"<[^>]+>", " ", x or "")).split())
        while p <= n:
            h = (HX.fetch(base.format(p=p, s=(p - 1) * 10)) or "").replace('\\"', '"')
            m = re.search(r"Page \d+ of (\d+)", h)
            if not m:
                raise ValueError(f"RentManager feed page {p}: no page count")
            n = int(m.group(1))
            for b in h.split('<div class="listing">')[1:]:
                f = {k: clean((re.search(rf'{c}">(.*?)</div>', b, re.S) or ["", ""])[1]) for k, c in
                     (("addr", "listingAddress"), ("det", "listingDetails"), ("price", "listingPrice"), ("desc", "listingDescription"))}
                out.append(f)
            p += 1
        return out
    feed = _feed_once("rentmanager:" + corp, load)
    groups = {}
    for u in feed:
        a = u["addr"].lower()
        if not any(re.match(re.escape(m.lower()) + r"(?= |$)", a) for m in params["address_match"]):
            continue
        g = lambda k: (re.search(rf"{k}:\s*([\w.]+)", u["det"]) or ["", ""])[1]
        rent = _num_or_blank((re.search(r"\$\s*([\d,]+)", u["price"]) or ["", ""])[1])
        rent = "" if rent in (0, 0.0) else rent
        beds = "0" if re.match(r"\s*studio\b", u["desc"], re.I) or re.search(r"Type:\s*Studio", u["det"]) else g("Bedrooms")
        sq = re.search(r"([\d,]{3,5})\s*(?:sq|sf)", u["desc"], re.I)
        unit = (re.search(r"#\s*([\w-]+)", u["addr"]) or ["", ""])[1]
        groups.setdefault((beds, g("Bathrooms"), rent, g("Available").lower() == "yes", sq.group(1).replace(",", "") if sq else ""), []).append(unit)
    rows = []
    for (beds, baths, rent, yes, sq), units in sorted(groups.items(), key=lambda x: str(x[0])):
        units = sorted(x for x in units if x)
        label = ("Studio" if beds == "0" else f"{beds} Bed") + (f" / {baths} Bath" if baths else "")
        label += f" (units {', '.join('#' + x for x in units[:4])}{' ...' if len(units) > 4 else ''})" if units else ""
        rows.append(HX._row(unit_or_floorplan_label=label, beds=beds, baths=baths, sqft=sq, base_rent=rent,
                            price_basis="listed_unit" if rent != "" else "",
                            availability="; ".join(x for x in ["available" if yes else "not available now (rent as the manager's list still prints it)" if rent != "" else "not available now",
                                                                f"{max(1, len(units))} unit(s)", params.get("note") or ""] if x),
                            price_status="listed" if rent != "" else "not_publicly_listed"))
    if not rows:
        rows = [_no_listings(f"manager feed loaded ({len(feed)} units); no unit of this building is in it today")]
    return rows


HX.EXTRACTORS.setdefault("rentmanager_units", rentmanager_units)


def sightmap_shared(url, params):
    """A SightMap that a manager shares between sister buildings (DTN Management, Michigan State 2026-12-15: "Berrytree Communities"
    holds Berrytree, The Hamptons and Waterbury Place; plan names end in "- Waterbury Place"). params.embed = the id in
    sightmap.com/embed/<id> (the api address is read from that page each run), params.plan_match = regex on the plan name, so a unit
    goes to one building only. params.strip = regex removed from the label: DTN's "(rate per person)" stands beside whole-apartment
    prices (Waterbury 4 bed "for 4 People (rate per person)" $3,354, while DTN's banner says $825 per person). params.note says so.
    Opt-in by pin."""
    h = HX.fetch(f"https://sightmap.com/embed/{params['embed']}").replace("\\/", "/")
    m = re.search(r"https:[^\"' ]*?/app/api/v1/[^\"' <]+", h)
    if not m:
        raise ValueError("SightMap embed page has no api address")
    rows = HX.sightmap(url, {"api_url": m.group(0)})
    keep = [r for r in rows if re.search(params.get("plan_match") or ".", r["unit_or_floorplan_label"], re.I)]
    for r in keep:
        lab = r["unit_or_floorplan_label"]
        for p in [params.get("strip"), params.get("plan_match")]:
            lab = re.sub(p, "", lab, flags=re.I) if p else lab
        r["unit_or_floorplan_label"] = re.sub(r"\s*[-–]\s*(?=—|$)", " ", re.sub(r"\(\s*\)", "", re.sub(r"\s{2,}", " ", lab))).strip(" -—")
        if params.get("note"):
            r["availability"] = "; ".join(x for x in [r.get("availability") or "", params["note"]] if x)
    if not keep:
        keep = [_no_listings("the shared map loaded; it names no plan of this building today")]
    return keep


HX.EXTRACTORS.setdefault("sightmap_shared", sightmap_shared)


def cg_synergy_match(url, params):
    """cg_synergy for a manager whose one domain covers several buildings (Victory, East Lansing 2026-12-15): keeps the plans whose
    name matches params.name_match (the street address stands in the name: "2BR/1BA - 745 Burcham Drive"). params.note is appended
    to the availability, e.g. "per person". Opt-in by pin."""
    import listing_adapters as _LA
    rows = [r for r in _LA.cg_synergy(url, params) if re.search(params["name_match"], r["unit_or_floorplan_label"], re.I)]
    for r in rows:
        if params.get("note") and r.get("beds") not in (0, 0.0, "0", "0.0", 1, 1.0, "1", "1.0"):
            r["availability"] = "; ".join(x for x in [r.get("availability") or "", params["note"]] if x)
    return rows or [_no_listings("the manager's plan feed loaded; no plan names this address")]


HX.EXTRACTORS.setdefault("cg_synergy_match", cg_synergy_match)


def greystar_page(url, params):
    """Greystar's own property page, https://www.greystar.com/<name>-<city>-<state>/p_<id> (from sitemap-pdp.xml; robots.txt allows it,
    plain HTTP). Second first-party source when the building's own site shows a bot check (The View on Collins, SkyVue, Campus Village,
    Michigan State 2026-12-15). The Next.js data in the page holds "floorplans" and one object per open unit; the price is the lowest
    base rent and its lease length is named in the availability. A student property lists plan images only ("contact the community"):
    its plans come out as layouts without rent. params.note is appended. Opt-in by pin."""
    t = HX.fetch(url).replace('\\"', '"')
    if '"unitCount"' not in t:
        raise ValueError("Greystar page has no property data")
    note = params.get("note") or ""
    dec = json.JSONDecoder()
    i = t.find('"floorplans":[')
    plans = {p["id"]: p for p in (dec.raw_decode(t[i + 13:])[0] if i >= 0 else [])}
    rows, seen = [], set()
    for m in re.finditer(r'\{"area":(\d+|null),"availableOn":"([\d-]+)","floorPlanId":"(\d+)","floorPlanLabel":"([^"]*)"(?:(?!"area":).)*?'
                         r'"minPrice":([\d.]+),"minBaseRentLeaseTerm":"(\d+)"(?:(?!"area":).)*?"unitNumber":"([^"]*)"', t, re.S):
        sq, on, pid, lab, price, term, unit = m.groups()
        if unit in seen:
            continue
        seen.add(unit)
        p = plans.get(pid) or {}
        rows.append((pid, HX._row(unit_or_floorplan_label=f"{lab} — APT {unit}", beds=p.get("bedroomCount", ""), baths=p.get("bathroomCount", ""),
                                  sqft="" if sq == "null" else sq, base_rent=price, price_basis="base", price_status="listed", layout_image_url=p.get("imageUrl") or "",
                                  availability="; ".join(x for x in [f"Available {on}", f"lowest base rent, {term}-month lease", note] if x))))
    have = {pid for pid, _ in rows}
    out = [r for _, r in rows]
    for pid, p in plans.items():
        if pid not in have:
            out.append(HX._row(unit_or_floorplan_label=p.get("label") or "", beds=p.get("bedroomCount", ""), baths=p.get("bathroomCount", ""), base_rent="",
                               layout_image_url=p.get("imageUrl") or "", availability="no available units listed", price_status="not_publicly_listed"))
    if not plans:
        for im, name in dict.fromkeys(re.findall(r'\{"url":"([^"]+)","floorplanName":"([^"]+)"', t)):
            m = re.match(r"(\d) BED(?:ROOM)?S?\s*(\d) BATH(?:ROOM)?S?(?:\s*-\s*([A-Z]\d))?", name, re.I)
            if m:
                out.append(HX._row(unit_or_floorplan_label=f"{m.group(1)} Bedroom {m.group(2)} Bathroom" + (f" - {m.group(3)}" if m.group(3) else ""), beds=m.group(1),
                                   baths=m.group(2), base_rent="", layout_image_url=im.replace(" ", "%20"), availability="; ".join(x for x in ["manager's page names the plan, prints no rent", note] if x),
                                   price_status="not_publicly_listed"))
    return out or [_no_listings("Greystar property page loaded; it names no plan and no unit today")]


HX.EXTRACTORS.setdefault("greystar_page", greystar_page)


# ---------------------------------------------------------------------------------------------------------------------
# Brokerage rental lists matched to condo communities by address (FIU condos, 2026-12-16)
# ---------------------------------------------------------------------------------------------------------------------
_DIR = {"northwest": "nw", "northeast": "ne", "southwest": "sw", "southeast": "se", "north": "n", "south": "s", "east": "e", "west": "w"}
_SUF = {"street": "st", "str": "st", "avenue": "ave", "av": "ave", "aven": "ave", "boulevard": "blvd", "terrace": "ter", "terr": "ter", "court": "ct",
        "drive": "dr", "road": "rd", "lane": "ln", "place": "pl", "circle": "cir", "cir": "cir", "trail": "trl", "way": "way", "highway": "hwy", "parkway": "pkwy"}


def addr_key(s):
    """ONE normalizer for county and brokerage addresses: '11195 SW 1 ST' == '11195 SW 1st St' == '11195 Southwest 1st Street, Apt 3'.
    Street part only (before the first comma, unit words and '#x' cut), lower case, ordinals dropped from numbers (105th -> 105), directionals
    and suffixes unified (TERR/TER/Terrace, AV/AVE/Avenue, W/West). Returns 'number street words' or ''."""
    s = (s or "").split(",")[0].lower().replace(".", " ")
    s = re.sub(r"\s*(?:#|\b(?:unit|apt|apartment|suite|ste)\b).*$", "", s)
    s = re.sub(r"(\d)(?:st|nd|rd|th)\b", r"\1", s)
    toks = [t for t in re.split(r"[^a-z0-9]+", s) if t]
    toks = [_DIR.get(t) or _SUF.get(t) or t for t in toks]
    return " ".join(toks) if toks and toks[0].isdigit() else ""


_FLR_PAGES = {}


def _flr_page(url, delay=4.0):
    """Shared per-process fetch of one public area page; a slow pace between distinct pages."""
    if url not in _FLR_PAGES:
        _time.sleep(delay)
        _FLR_PAGES[url] = HX.fetch(url)
    return _FLR_PAGES[url]


def florida_lux_rentals(url, params):
    """floridaluxrealestate.com public area pages (/sweetwater-condos-for-rent, /miami-..., /doral-..., /kendall-...): robots.txt allows the area
    pages and /property/ pages and disallows /search, /api/ and filter query strings, so only the plain area pages are read, once per run and shared by
    every pinned community. params.pages = list of area page paths; params.addresses = the community's county addresses (cache/condos.json), matched by
    addr_key; params.community = name for the row note. Site pages 24 listings on the first screen of a big area (Miami 3,215, Doral, Kendall): a unit
    beyond the first screen is not seen (the note says so). One row per active listing at a matched address, with rent, beds, baths, sqft, listing
    age or status and the property page as source_url; no photos, descriptions or agent names. Returns no rows when nothing is listed (pin sets
    empty_ok). Public brokerage page with an MLS 'personal, non-commercial use' notice; Elijah approved relaying facts with a link (2026-12-16)."""
    want = {addr_key(a) for a in params.get("addresses") or [] if addr_key(a)}
    rows, seen = [], set()
    for path in params.get("pages") or []:
        page = _flr_page(urllib.parse.urljoin(url, path) if not path.startswith("http") else path)
        urls = {}
        for m in re.finditer(r'"url":"(https://www\.floridaluxrealestate\.com/property/[^"]+)","name":"([^"]+)"', page.replace('\\"', '"')):
            urls[addr_key(m.group(2)) + "|" + m.group(2).split(",")[0].split("#")[-1].strip().lower()] = m.group(1)
        text = " ".join(_h.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", page))).split()) if False else \
            " ".join(__import__("html").unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", page))).split())
        for m in re.finditer(r"(?:(\d+ Days on Market|Newly Listed|Price Reduced)\s+)?(?:Condo|Townhouse|Apartment|House)[A-Za-z ]* for Rent \$([\d,]+)\s+(\d+) bd \S+ (\d+(?:\.\d)?) ba(?: \S+ ([\d,]+) sqft)?\s+(\d+ [^,#]+?)(?: # ?([\w-]+))?, [A-Za-z ]+, FL (\d{5})", text):
            age, rent, bd, ba, sq, street, unit, zipc = m.groups()
            if addr_key(street) not in want:
                continue
            link = urls.get(addr_key(street) + "|" + (unit or "").lower()) or next((v for k, v in urls.items() if k.startswith(addr_key(street) + "|") and k.endswith("|" + (unit or "").lower())), "")
            key = (addr_key(street), unit)
            if key in seen:
                continue
            seen.add(key)
            rows.append(HX._row(unit_or_floorplan_label=f"#{unit}" if unit else street, beds=bd, baths=ba, sqft=(sq or "").replace(",", ""),
                                base_rent=float(rent.replace(",", "")), price_basis="listed monthly rent",
                                availability=age or "listed", source_notice="personal use notice; relay with link approved 2026-12-16; first screen of the site's area page only",
                                price_status="listed", source_url=link or urllib.parse.urljoin(url, path), source_type="locator"))
    return rows


HX.EXTRACTORS["florida_lux_rentals"] = florida_lux_rentals


# Dawn Realty Gainesville rental report as a named adapter (UF 2026-12-16)
DAWN_NOTICE = "personal use notice; relay with link approved 2026-12-16"    # internal field source_notice only: never in a visible field


def dawn_realty_rentals(url, params):
    """Named adapter for the public iHomefinder rental report of Dawn Realty Gainesville
    (https://www.dawnrealtygainesville.com/listing-report/Rental/871682/, MLS rentals of every brokerage in the county,
    ~300 cards, 24 a page). robots.txt allows all; the page carries a "personal, non-commercial use" notice, and Elijah
    approved relaying facts with a link on 2026-12-16 (brief rule change). Facts only: unit, beds, baths, sqft, rent; no photos, remarks or agent names. The whole report is fetched once per refresh (`_ihf_feed`
    caches it for the process) and shared by every pinned community.
    params.address_match = the community's street prefixes (roster address + parcel range, as sierra_idx_feed).
    One row per active rental at a matched address; the row's source_url is the exact report page it was read on
    (?pg=N), source_type "locator", source_notice the line above. No match -> no rows (the pin sets empty_ok)."""
    base = re.sub(r"[?&]pg=\d+", "", url).rstrip("?&")
    rows = []
    for c in _ihf_feed(url, int(params.get("max_pages") or 40)):
        if not c["rental"] or not _addr_matches(c["addr"], params.get("address_match")):
            continue
        full, half = c["info"].get("bath", ("", ""))
        price = _num_or_blank(c["price"])
        if price == "":
            continue
        rows.append(HX._row(unit_or_floorplan_label=_addr_label(c["addr"]), beds=c["info"].get("bed", ("",))[0],
                            baths=f"{full}.5" if half and half != "0" else full, sqft=c["info"].get("sqft", ("",))[0],
                            base_rent=price, price_basis="listed_unit",
                            availability="; ".join(x for x in ["listed unit (price for this unit only)", params.get("note") or ""] if x),
                            price_status="listed", source_url=f"{base}?pg={c.get('pg') or 1}", source_type="locator",
                            source_notice=DAWN_NOTICE))
    return rows


HX.EXTRACTORS["dawn_realty_rentals"] = dawn_realty_rentals


def legacy_residential_plans(url, params):
    """Legacy Residential's community sites (legacylakeside.com, legacycoralpalms.com, legacymeadowgreen.com, legacyvillavicenza.com,
    legacyresidential.com/communities/...): the floor-plans page prints the plan names once as a heading row ("Floor Plans Model A Model B1 Model B2
    Model B3") and then one block per plan in the same order: "Beds: 2 Baths: 2 SQFT: 810 Rent: $2,300 - $2,300 5 Unit(s) Available". Names are taken from the
    heading row by position (only when the counts agree, else the label is "N Bed / N Bath"). base_rent = low end of the rent, range and unit count in
    the note. Plain HTTP, a clean browser load on a 403. No block -> no rows."""
    import html as _h
    try:
        h = HX.fetch(url)
    except Exception:
        h = _clean_page(url)
    t = " ".join(_h.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", h))).split())
    blocks = list(re.finditer(r"Beds?: (\d|Studio) Baths?: (\d(?:\.\d)?) SQFT: ([\d,]+) Rent: \$([\d,]+)(?: - \$([\d,]+))? (\d+) Unit", t))
    if not blocks:
        return []
    head = t[:blocks[0].start()]
    head = head[head.rfind("Floor Plans") + len("Floor Plans"):] if "Floor Plans" in head else head[-200:]
    names = re.findall(r"Model [A-Z]\d?(?: w/ [A-Za-z]+)?", head)
    rows, seen = [], set()
    for k, m in enumerate(blocks):
        bd, ba, sq, lo, hi, n = m.groups()
        key = (bd, ba, sq, lo)
        if key in seen:
            continue
        seen.add(key)
        nm = names[k] if len(names) == len(blocks) else f"{bd} Bed / {ba} Bath"
        rows.append(HX._row(unit_or_floorplan_label=nm, beds="0" if bd == "Studio" else bd, baths=ba, sqft=sq.replace(",", ""),
                            base_rent=float(lo.replace(",", "")), price_basis="starting at (plan)",
                            availability=f"rent ${lo}" + (f" - ${hi}" if hi else "") + f"; {n} unit(s) available", price_status="listed"))
    return rows


HX.EXTRACTORS["legacy_residential_plans"] = legacy_residential_plans


# RealVista (realvista.com), South Florida brokerage with the Miami and Beaches MLS feeds, as a named adapter (FIU 2026-12-16)
REALVISTA_NOTICE = "personal use notice; relay with link approved 2026-12-16"    # internal field source_notice only: never in a visible field
_RV = {"urls": None, "pages": {}}
_STREET_TYPES = set(_SUF.values()) | {"st", "ave", "blvd", "ter", "ct", "dr", "rd", "ln", "pl", "cir", "trl", "way", "hwy", "pkwy", "path"}


# a room in a shared unit is not the unit's rent (2026-12-16: $875 "1 bed" at 1350 SW 122nd Ave was a room in a 1,170 sq ft condo)
_RV_ROOM = re.compile(r"\b(?:room (?:for|to) rent|private room|rent(?:ing)? (?:a |one |the )?(?:bed)?room|room ?mates? wanted|use (?:of )?the (?:whole |entire )?(?:condo|kitchen)|"
                      r"shared? (?:kitchen|bathroom|apartment|condo|unit))\b", re.I)


def _rv_fetch(url, delay=2.0):
    """One plain request, 2 s apart. 403 / 429 is raised, so the run reports a failed source instead of 'nothing for rent'."""
    _time.sleep(delay)
    return HX.fetch(url)


def _rv_urls():
    """All listing page URLs from the public sitemap, once per run, as (normalized slug, url)."""
    if _RV["urls"] is None:
        idx = re.findall(r"<loc>\s*([^<\s]+)", _rv_fetch("https://realvista.com/sitemap.xml"))
        urls = [u for m in idx if re.search(r"/listings(?:-\d+)?\.xml$", m)
                for u in re.findall(r"<loc>\s*(https://realvista\.com/listing/[^<\s]+)", _rv_fetch(m))]
        if len(urls) < 5000:           # 2026-12-16: tens of thousands; a short list means the sitemap changed, not that nothing is listed
            raise RuntimeError(f"realvista sitemap returned only {len(urls)} listing pages")
        _RV["urls"] = [(" ".join(_DIR.get(t) or _SUF.get(t) or re.sub(r"^(\d+)(?:st|nd|rd|th)$", r"\1", t)
                                 for t in u.rstrip("/").rsplit("/", 1)[-1].split("-")) + " ", u) for u in dict.fromkeys(urls)]
    return _RV["urls"]


def _rv_listing(url):
    """Facts of one listing page from its schema.org block, or None when the page is gone or has no block. Agent, brokerage, photos and
    description are never read out."""
    import html as _h
    if url not in _RV["pages"]:
        try:
            page = _rv_fetch(url)
        except urllib.error.HTTPError as e:
            if e.code not in (404, 410):
                raise
            page = ""
        out = None
        for block in re.findall(r'(?s)<script[^>]*application/ld\+json[^>]*>(.*?)</script>', page):
            try:
                d = json.loads(block)
            except ValueError:
                continue
            for g in d.get("@graph") or [d]:
                if g.get("@type") == "RealEstateListing":
                    o, a = g.get("offers") or {}, g.get("about") or {}
                    ps = o.get("priceSpecification") or {}
                    text = " ".join(_h.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", page))).split())
                    st = re.search(r"\bFor (rent|sale) (Active|Coming soon|Under contract|Pending|Rented|Leased|Closed|Sold|[A-Z]\w+)", text)
                    out = {"rent": "LeaseOut" in json.dumps(o.get("businessFunction") or ""), "monthly": ps.get("unitCode") == "MON",
                           "price": o.get("price"), "in_stock": str(o.get("availability") or "").endswith("InStock"),
                           "status": st.group(2) if st else "", "label": st.group(1) if st else "", "beds": a.get("numberOfBedrooms"),
                           "baths_full": a.get("numberOfFullBathrooms"), "baths": a.get("numberOfBathroomsTotal"),
                           "sqft": (a.get("floorSize") or {}).get("value"), "name": g.get("name") or "", "condo": a.get("name") or "",
                           "listed": g.get("datePosted") or "",
                           "room": bool(_RV_ROOM.search(text[:text.find("The text above is the listing description")])),
                           "building_page": next(iter(re.findall(r'href="(?:https://realvista\.com)?(/buildings?/[^"?#]+)"[^>]*>(?:(?!</a>).)*?in this building', page, re.S)), "")}
        _RV["pages"][url] = out
    return _RV["pages"][url]


_PAST = {}
_PAST_ERR = {}
_PAST_BUILDING = {}
_PAST_LOCK = _threading.Lock()

# contactplatinum.com public ShowcaseIDX "Sold" search. showcaseidx.com robots.txt allows the site and asks for a 10s
# crawl-delay. The guest lead token is read from the search page at rebuild time and is never written to disk.
# Box is the 165 FIU condo pins (buildings.json, 2026-12-18) padded ~2 km: south, west, north, east.
PLATINUM_SEARCH = "https://contactplatinum.com/florida-search/"
PLATINUM_LISTING_URL = "https://contactplatinum.com/properties/listing/SEF/{mls}/{city}/{slug}"
PLATINUM_BOX = (25.7064, -80.4323, 25.8019, -80.3080)
_SIDX_KEEP = ("address", "unit_number", "city", "zip", "subdivision", "building", "status", "sale_type", "property_type",
              "price", "bedrooms", "bathrooms", "halfbaths", "sqft", "year_built", "latitude", "longitude", "close_date",
              "orig_mls_number", "public_mls_id", "image", "images_total")


def _history_path(history_file):
    from pathlib import Path
    return Path(__file__).resolve().parent.parent / history_file


def _platinum_guest():
    """website_uuid and the page's guest lead token. The token is a public page value, not a secret we store."""
    page = HX.fetch(PLATINUM_SEARCH)
    uuid = re.search(r"website_uuid = '([^']+)'", page or "")
    token = re.search(r"lead_token\s*=\s*'([^']+)'", page or "")
    if not (uuid and token):
        raise RuntimeError("contactplatinum search page did not publish a ShowcaseIDX guest session")
    return uuid.group(1), token.group(1)


def _sidx_search(uuid, token, body):
    import urllib.request
    import urllib.parse
    import urllib.error
    q = urllib.parse.urlencode({"website_uuid": uuid, "lead_token": token})
    req = urllib.request.Request("https://search.showcaseidx.com/api/search/results?" + q,
                                 data=json.dumps(body).encode(),
                                 headers={"User-Agent": HX.UA, "Content-Type": "application/json", "Accept": "application/json",
                                          "Origin": "https://contactplatinum.com", "Referer": PLATINUM_SEARCH})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        # the request URL carries the guest token; do not put that URL in the error
        if e.code in (401, 403, 429):
            raise RuntimeError(f"showcaseidx search refused HTTP {e.code}; not retried") from None
        raise RuntimeError(f"showcaseidx search HTTP {e.code}") from None


def rebuild_platinum_area(dest, delay=10, post=None, guest=None):
    """Write the gitignored past-rent cache showcaseidx_area.js used to leave on disk.

    One public sold-search of the FIU condo box. The search answers at most about nine pages for one box
    (page 10 came back empty on 2026-12-18 while total was still 7,473), so a box over 400 is split in four,
    the same way showcaseidx_area.js does. Facts and image links only (that script's field list): no agent,
    office, phone, email or remarks. Pages are 10 seconds apart. A refusal or a short page stops the run.
    The file is written only after every box finishes, so a failed run leaves the cache absent."""
    import datetime as _dt
    post = post or _sidx_search
    uuid, token = (guest or _platinum_guest)()
    south, west, north, east = PLATINUM_BOX
    kept, sent = {}, {"n": 0}

    def ask(bounds, page):
        if sent["n"] and delay:
            _time.sleep(delay)
        n, w, s, e = bounds
        body = {"page": page, "sale_type": "Sold", "max_price": 7000, "bounds": f"{n},{w},{s},{e}",
                "use_bounds": True, "map_center": {"lat": (n + s) / 2, "lng": (e + w) / 2, "lon": (e + w) / 2},
                "map_zoom": 14, "status": []}
        last = None
        for attempt in range(4):
            try:
                data = post(uuid, token, body)
                break
            except OSError as e:
                last = e
            except RuntimeError as e:
                # 403 / 429 is a refusal and is not retried. A 502/503/504 is a gateway blip.
                if not any(f"HTTP {c}" in str(e) for c in (502, 503, 504)):
                    raise
                last = e
            if attempt == 3:
                raise last
            print(f"    platinum history retry {attempt + 1} after {type(last).__name__}", flush=True)
            if delay:
                _time.sleep(delay)
        sent["n"] += 1
        return data

    def absorb(batch):
        for x in batch:
            key = (x.get("orig_mls_number") or x.get("address") or "") + str(x.get("status") or "")
            if key in kept:
                continue
            kept[key] = {k: x[k] for k in _SIDX_KEEP if k in x and x[k] not in (None, "")}

    def walk(bounds, depth):
        data = ask(bounds, 1)
        batch = data.get("results") or []
        total = int(data.get("total") or 0)
        n, w, s, e = bounds
        print(f"    platinum history depth {depth} {n:.3f},{w:.3f} total {total} kept {len(kept)}", flush=True)
        if total > 400 and depth < 5:
            cy, cx = (n + s) / 2, (e + w) / 2
            for q in ((n, w, cy, cx), (n, cx, cy, e), (cy, w, s, cx), (cy, cx, s, e)):
                walk(q, depth + 1)
            return
        absorb(batch)
        got, page = len(batch), 1
        while batch and total and got < total and page < 40:
            page += 1
            data = ask(bounds, page)
            batch = data.get("results") or []
            if not batch:
                raise RuntimeError(f"platinum history page {page} empty at {got}/{total}; cache not written")
            absorb(batch)
            got += len(batch)
            print(f"    platinum history page {page}: {got}/{total} kept {len(kept)}", flush=True)
        if total and got < total:
            raise RuntimeError(f"platinum history stopped at {got} of {total}; cache not written")

    walk((north, west, south, east), 0)
    if not kept:
        raise RuntimeError("platinum history returned no rows; cache not written")
    payload = {"source": PLATINUM_SEARCH, "listing_url": PLATINUM_LISTING_URL,
               "box": [south, west, north, east], "read": _dt.datetime.now().isoformat(timespec="seconds"),
               "rows": list(kept.values())}
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".tmp")
    tmp.write_text(json.dumps(payload))
    tmp.replace(dest)
    return payload


def load_past_history(history_file):
    """The past-rent file, or a live rebuild when the gitignored platinum cache is not on this clone.

    One rebuild per process. Later buildings wait for it instead of each starting a search. A failed rebuild is
    remembered so the rest of the run fails fast with the same error instead of scraping the sold search again."""
    f = _history_path(history_file)
    key = str(f)
    with _PAST_LOCK:
        if key in _PAST:
            return _PAST[key]
        if key in _PAST_ERR:
            raise _PAST_ERR[key]
        if f.is_file():
            _PAST[key] = json.loads(f.read_text())
            return _PAST[key]
        if key in _PAST_BUILDING:
            ev, owner = _PAST_BUILDING[key], False
        else:
            ev, owner = _threading.Event(), True
            _PAST_BUILDING[key] = ev
    if not owner:
        ev.wait()
        with _PAST_LOCK:
            if key in _PAST:
                return _PAST[key]
            raise _PAST_ERR.get(key) or FileNotFoundError(history_file)
    try:
        if "platinum" in f.parts and f.name == "area.json":
            data = rebuild_platinum_area(f)
        else:
            raise FileNotFoundError(f"past-rent history is not on disk and has no live rebuild: {history_file}")
    except Exception as e:
        with _PAST_LOCK:
            _PAST_ERR[key] = e
            _PAST_BUILDING.pop(key, None)
            ev.set()
        raise
    with _PAST_LOCK:
        _PAST[key] = data
        _PAST_BUILDING.pop(key, None)
        ev.set()
    return data


def past_rentals(want, history_file, months=24):
    """Rents of units already rented, from the local file written by showcaseidx_area.js (a brokerage's public "Sold" search, which marks rentals
    Rented/Leased and dates them). A fresh clone has no gitignored cache: the FIU platinum file is fetched and written on that miss
    (`load_past_history`). One row per bed/bath type at the wanted addresses: lowest and highest rent of the last 12 months, or of the last
    `months` when that has none, how many units and the latest date. The availability text always says the units are not available now.
    Rooms and oddities are dropped (under $800, or rent outside $1.20-$5.00 a sq ft). Unit numbers are not kept. No ZIP check:
    the file covers one map box, and agents often type a neighbour ZIP."""
    import datetime as _dt
    d = load_past_history(history_file)
    read = _dt.date.fromisoformat(d["read"][:10])
    types = {}
    for r in d["rows"]:
        if r.get("status") != "Rented/Leased" or not r.get("close_date") or not r.get("address"):
            continue
        k = addr_key(r["address"])
        if not any(k == w or (k.startswith(w + " ") and k[len(w):].split()[0] not in _STREET_TYPES) for w in want):
            continue
        day = _dt.datetime.strptime(r["close_date"], "%m/%d/%Y").date()
        rent, sq = float(r.get("price") or 0), float(r.get("sqft") or 0)
        if rent < 800 or (read - day).days > months * 30.5 or (sq and not 1.2 <= rent / sq <= 5):
            continue
        half = int(float(r.get("halfbaths") or 0)); full = int(float(r.get("bathrooms") or 0)) - half      # the feed counts half baths in the total
        types.setdefault((str(r.get("bedrooms") or ""), (f"{full}.5" if half else str(full)) if full else ""), []).append((day, rent, sq, r["orig_mls_number"], r["address"], r["city"]))
    rows = []
    for (beds, baths), L in sorted(types.items()):
        year = [x for x in L if (read - x[0]).days <= 366]
        use, span = (year, "the last 12 months") if year else (L, f"the last {months} months")
        lo, hi, last = min(x[1] for x in use), max(x[1] for x in use), max(use)
        sizes = sorted(x[2] for x in use if x[2])
        note = f"rented, not available now; last rented {last[0]:%m/%d/%Y}"
        if hi > lo:
            note += f"; advertised range ${lo:.0f}-${hi:.0f}"
        note += f"; {len(use)} rented in {span}"
        rows.append(HX._row(unit_or_floorplan_label=("Studio" if beds == "0" else f"{beds} Bed") + (f" / {baths} Bath" if baths else ""), beds=beds, baths=baths,
                            sqft=str(int(sizes[len(sizes) // 2])) if sizes else "", base_rent=lo, price_basis="past rent (rented units)", availability=note,
                            price_status="past_rent", source_url=d["listing_url"].format(mls=last[3], city=last[5].replace(" ", "-"), slug=re.sub(r"[^A-Za-z0-9]+", "-", last[4])),
                            source_type="locator", source_notice=REALVISTA_NOTICE))
    return rows


def realvista_rentals(url, params):
    """realvista.com listing pages: the public sitemap lists every active MLS listing with its address in the URL
    (/listing/<address>-<unit>-<city>-fl-<mls>/), so only pages at a pinned community's addresses are opened. robots.txt allows /listing/ and the
    sitemaps for Claude and disallows query strings and /api/, neither used. params.addresses = the community's county addresses (addr_key form);
    params.zips = its ZIP codes, checked on the page because Hialeah and Miami Beach reuse street numbers; params.skip_file = json list of URLs
    already seen as sales (an MLS number never turns from sale to rent), so a weekly run opens little. One row per active monthly rental of a whole unit (rooms in shared
    condos are dropped by their wording or by a rent under $1.20 a sq ft): unit, beds,
    baths, sqft, rent, listed date, page link. No photos, description, agent or brokerage names. Nothing for rent = no rows (pin sets empty_ok);
    a refusal or a changed sitemap raises."""
    from pathlib import Path
    want = {addr_key(a) for a in params.get("addresses") or [] if addr_key(a)}
    zips = set(params.get("zips") or [])
    skip_path = Path(__file__).resolve().parent.parent / params["skip_file"] if params.get("skip_file") else None
    sales = set(json.loads(skip_path.read_text())) if skip_path and skip_path.exists() else set()
    n0, rows, seen = len(sales), [], set()
    for slug, page in _rv_urls():
        k = next((w for w in want if slug.startswith(w + " ")), None)
        if not k or page in sales or slug[len(k):].split()[0] in _STREET_TYPES:      # '13 st' must not take '13 st cir'
            continue
        f = _rv_listing(page)
        if not f:
            continue
        if not f["rent"]:
            if f["price"]:
                sales.add(page)
            continue
        z = re.search(r"FL (\d{5})", f["name"])
        if not (f["monthly"] and f["in_stock"] and f["label"] == "rent" and f["status"] == "Active" and f["price"]) or (zips and z and z.group(1) not in zips):
            continue
        if f["room"] or (f["sqft"] and f["price"] / float(f["sqft"]) < 1.2):
            continue
        unit = re.search(r"#\s*([\w-]+)", f["name"])
        key = (k, (unit.group(1) if unit else "").lower())
        if key in seen:                  # the same unit is sometimes in both MLS feeds
            continue
        seen.add(key)
        half = (f["baths"] or 0) - (f["baths_full"] or 0) if f["baths"] and f["baths_full"] else 0
        rows.append(HX._row(unit_or_floorplan_label=f"#{unit.group(1)}" if unit else f["name"].split(",")[0], beds="" if f["beds"] is None else str(f["beds"]),
                            baths=(f"{f['baths_full']}.5" if half else str(f["baths"] or "")), sqft=str(f["sqft"] or ""), base_rent=float(f["price"]),
                            price_basis="listed monthly rent", availability=f"listed {f['listed'][:10]}" if f["listed"] else "listed", price_status="listed",
                            source_url=page, source_type="locator", source_notice=REALVISTA_NOTICE))
    if skip_path and len(sales) > n0:
        skip_path.parent.mkdir(parents=True, exist_ok=True)
        skip_path.write_text(json.dumps(sorted(sales), indent=0))
    if not rows and params.get("history_file"):      # nothing for rent today: show what units rented for
        rows = past_rentals(want, params["history_file"])
    return rows


HX.EXTRACTORS["realvista_rentals"] = realvista_rentals


_PRICE_LI = re.compile(
    r"^\$?\s*([\d,]{3,6})\s*/\s*Month(?:\s*\(\s*(\d+)\s*BR\s*/\s*([\d\.]+)\s*BA\s*\))?$", re.I)
_SKIP_DESC = re.compile(r"sq\.?\s*ft|^\d+\s*bed|parking included|application|deposit|\bfee\b", re.I)


def _westside_icon_items(html):
    return [re.sub(r"\s+", " ", x).strip()
            for x in re.findall(r'elementor-icon-list-text">\s*([^<]{1,80}?)\s*<', html or "")]


def _westside_descriptor(items, rent, beds):
    """The line under a price that names the unit ('Furnished', 'Full Unit') when the legacy parser left it off."""
    want = str(beds).split(".")[0] if beds not in ("", None) else ""
    for i, item in enumerate(items):
        m = _PRICE_LI.match(item)
        if not m or HX._num(m.group(1)) != HX._num(rent):
            continue
        if m.group(2) and want and m.group(2) != want:
            continue
        for nxt in items[i + 1:i + 5]:
            if _PRICE_LI.match(nxt):
                break
            if nxt and not _SKIP_DESC.search(nxt):
                return nxt
    return ""


def _westside_plan_images(html):
    """Floor-plan files in the Elementor gallery. They sit on the <a href>, not on an <img>, so westside_prose misses them."""
    found, seen = [], set()
    for u in re.findall(r'(?:href|data-thumbnail|data-src|src)="(https://www\.westsidegroup\.com/wp-content/uploads/[^"]+)"', html or ""):
        if u in seen or "/elementor/thumbs/" in u:
            continue
        if re.search(r"floor|plan|dimension", u, re.I):
            seen.add(u)
            found.append(u)
    return found


def _westside_plan_for(urls, beds):
    if not urls:
        return ""
    b = str(beds).split(".")[0] if beds not in ("", None) else ""
    if b:
        hit = next((u for u in urls if re.search(rf"(?:^|[^0-9]){b}\s*br|{b}-?br|{b}-?bed", u, re.I)), "")
        if hit:
            return hit
    return urls[0] if len(urls) == 1 else ""


def westside_page(url, params):
    """Westside Group property page (westside_prose) plus two fixes seen on Envoy and Hyde Park Court (UT, 2026-12-18).

    The legacy parser always appends an AppFolio '(no public pricing found)' stub when that portal has no vacancy,
    even after the page's own icon list already priced the building. Drop that stub when a real row exists.
    Gallery floor plans are anchor hrefs (`hyde-park-court-1br-floor-tour.webp`); attach one per bed count when the
    row has no image. A following icon-list line such as 'Furnished' replaces the generic 'advertised unit' label.
    """
    rows = HX.westside_prose(url, params)
    html = HX.fetch(url)
    items = _westside_icon_items(html)
    plans = _westside_plan_images(html)
    real = [r for r in rows if (r.get("base_rent") not in ("", None)) and not str(r.get("unit_or_floorplan_label") or "").startswith("(")]
    out = []
    for r in rows:
        lab = r.get("unit_or_floorplan_label") or ""
        if real and lab.startswith("(no public pricing"):
            continue
        if lab.lower().startswith("advertised unit"):
            desc = _westside_descriptor(items, r.get("base_rent"), r.get("beds"))
            if desc:
                r = dict(r, unit_or_floorplan_label=(desc + lab[len("advertised unit"):]).strip())
        if not r.get("layout_image_url"):
            img = _westside_plan_for(plans, r.get("beds"))
            if img:
                r = dict(r, layout_image_url=img)
        out.append(r)
    return out


HX.EXTRACTORS["westside_page"] = westside_page

RENTABLE_NOTICE = "rentable.co is a listing site; this building's unit rows were requested by Elijah 2026-12-18. The host stays in is_ils, so detect() will not select it."


def rentable_units(url, params):
    """One rentable.co building page (Tower View, UT 2026-12-18). Opt-in: params.owner_ok must be set.

    Each `.floor-plan-table-unit-row` is one listing. Rented rows stay, with 'Rented' in availability and
    price_status not_publicly_listed. The card's slide.jpeg is a listing photo, not a floor plan, so no image.
    """
    if not params.get("owner_ok"):
        raise RuntimeError("rentable_units is off unless the pin sets params.owner_ok (rentable.co is an ILS host)")
    import lxml.html
    root = lxml.html.fromstring(HX.fetch(url))
    rows = []
    for sec in root.xpath(f"//section[{_cls('floor-plan-group-item')}]"):
        title = _t(_first(sec, f".//*[{_cls('floor-plan-title')}]"))
        header = _t(_first(sec, f".//*[{_cls('floor-plan-info-container')}]"))
        beds, baths = _beds(title), _baths(title)
        sq = re.search(r"([\d,]{3,5})\s*ft", header, re.I)
        sqft = sq.group(1).replace(",", "") if sq else ""
        for unit in sec.xpath(f".//div[{_cls('floor-plan-table-unit-row')}]"):
            cols = [_t(c) for c in unit.xpath(f"./div[{_cls('flex-7')}]//div[{_cls('floor-plan-table-unit-col')}]")]
            cols = [c for c in cols if c and c.lower() != "view"]
            if len(cols) < 2:
                continue
            name, price_s, status = cols[0], cols[1], cols[2] if len(cols) > 2 else ""
            price = _price(price_s)
            rented = bool(re.search(r"\brented\b", status, re.I))
            rows.append(HX._row(
                unit_or_floorplan_label=name, beds=beds, baths=baths, sqft=sqft, base_rent=price,
                price_basis="listed_unit" if price != "" else "",
                availability=status or ("Rented" if rented else ""),
                price_status="not_publicly_listed" if rented or price == "" else "listed",
                source_url=url, source_type="third_party_directory", source_notice=RENTABLE_NOTICE))
    return rows


HX.EXTRACTORS["rentable_units"] = rentable_units


def livelease_rows_from_csv(text):
    """Rows from the unit table baked into a LiveLease bundle.

    The Dime widget (livelease-dime.web.app, 2026-12-18) does not render prices into the HTML shell.
    The Vite bundle holds one CSV template: rent is the number the UI shows, currentSubState Occupied is
    hidden, and recurringCharges is not added to that rent. Header cells are trimmed the same way the
    bundle's CSV parser trims them."""
    reader = csv.reader(io.StringIO((text or "").strip()))
    try:
        header = [h.strip() for h in next(reader)]
    except StopIteration:
        return []
    rows = []
    for rec in reader:
        if not any(c.strip() for c in rec):
            continue
        d = {header[i]: (rec[i].strip() if i < len(rec) else "") for i in range(len(header))}
        if d.get("currentSubState", "").lower() == "occupied":
            continue
        rent = _num_or_blank(d.get("rent"))
        if rent == "":
            continue
        name = d.get("name") or d.get("id") or ""
        avail = d.get("available") or ""
        feat = d.get("features") or ""
        note = "; ".join(x for x in [f"available {avail}" if avail else "", feat] if x)
        rows.append(HX._row(
            unit_or_floorplan_label=f"Unit {name}",
            beds=_bed_norm(d.get("bedrooms") or ""),
            baths=d.get("bathrooms") or "",
            sqft=(d.get("sqft") or "").replace(",", ""),
            base_rent=rent, price_basis="listed_unit",
            availability=note or "listed unit",
            price_status="listed"))
    return rows


def _livelease_csv_text(js):
    m = re.search(r"`(id\s*,name\s*,line,type,floor,currentState[\s\S]*?)`", js or "")
    if not m:
        raise RuntimeError("livelease bundle has no unit CSV")
    return m.group(1)


def livelease_csv(url, params):
    """UrbanMix LiveLease shell (The Dime). Fetch the HTML, then the /assets/index-*.js module it points at,
    and read the unit CSV in that module. One plain HTTP pair. No browser."""
    from urllib.parse import urljoin
    html = HX.fetch(url)
    m = re.search(r'src="([^"]*?/assets/index-[^"]+\.js)"', html or "")
    if not m:
        raise RuntimeError(f"livelease page has no bundle: {url}")
    js = HX.fetch(urljoin(url, m.group(1)))
    rows = livelease_rows_from_csv(_livelease_csv_text(js))
    if not rows:
        return [_no_listings(params.get("empty_label") or "page loaded; no apartment of this building is listed today")]
    return rows


HX.EXTRACTORS["livelease_csv"] = livelease_csv


def sightmap_priced(url, params):
    """SightMap units that actually carry a rent.

    The Ludlow's map (2026-12-18) lists the whole unit stack with price, display_price, and available_on
    null on every unit. The stock sightmap reader would emit one unpriced row per unit. Keep priced units
    only; when none have a rent, one '(no active listings)' row."""
    rows = HX.sightmap(url, params)
    priced = [r for r in rows if r.get("price_status") == "listed" and r.get("base_rent") not in ("", None)]
    if priced:
        return priced
    return [_no_listings(params.get("empty_label") or "feed loaded; no apartment is listed with a rent today")]


HX.EXTRACTORS["sightmap_priced"] = sightmap_priced


def university_partners_rows(html, url, params):
    """Parse a University Partners 2026 floor-plans page. One dialog per plan."""
    import lxml.html
    root = lxml.html.fromstring(html or "")
    dialogs = root.xpath("//dialog[contains(@class,'floorplan-modal')]")
    if not dialogs:
        raise ValueError("University Partners floor-plans page has no floorplan-modal")
    note = params.get("note") or ""
    rows = []
    for dlg in dialogs:
        code = _t(_first(dlg, ".//*[contains(@class,'floorplan-modal__name')]"))
        spec = _t(_first(dlg, ".//*[contains(@class,'floorplan-modal__spec')]"))
        bm = re.search(r"(\d+)\s*Bed(?:room)?s?\s*\|\s*([\d.]+)\s*Bath", spec, re.I)
        beds = bm.group(1) if bm else ""
        baths = bm.group(2) if bm else ""
        img_el = _first(dlg, ".//img[contains(@class,'floorplan-modal__plan')]")
        img = (img_el.get("src") or "").strip() if img_el is not None else ""
        sold = "floorplan-modal--sold" in (dlg.get("class") or "")
        opts = []
        for li in dlg.xpath(".//li[contains(@class,'fpopts__row')]"):
            oname = _t(_first(li, ".//*[contains(@class,'fpopts__name')]"))
            oprice = _num_or_blank(_t(_first(li, ".//*[contains(@class,'fpopts__price')]")))
            if oname or oprice != "":
                opts.append((oname, oprice))
        if not opts:
            start = _num_or_blank(_t(_first(dlg, ".//*[contains(@class,'fprate__now')]")))
            if start != "":
                opts = [("", start)]
        if not opts:
            rows.append(HX._row(
                unit_or_floorplan_label=code, beds=beds, baths=baths, layout_image_url=img,
                availability="; ".join(x for x in ["Sold Out" if sold else "plan listed with no price", note] if x),
                price_status="not_publicly_listed"))
            continue
        for oname, price in opts:
            label = f"{code} ({oname})" if oname else code
            head = "Sold Out" if sold and price == "" else ("Starting at" if price != "" else "plan listed with no price")
            rows.append(HX._row(
                unit_or_floorplan_label=label, beds=beds, baths=baths, layout_image_url=img,
                base_rent=price, price_basis="base" if price != "" else "",
                availability="; ".join(x for x in [head, note] if x),
                price_status="listed" if price != "" else "not_publicly_listed"))
    return rows


def university_partners_plans(url, params):
    """University Partners 2026 WordPress theme (Red Cedar Flats, 2026-12-18).

    `/wp-json/theme/entrata/v1/floor-plans` is HTTP 404 `rest_no_route`, and `/wp-json/`
    itself is 404, while the floor-plans page is server-rendered. Each plan is a
    `<dialog class="floorplan-modal">`: plan code, "N Bed | N Bath", a Starting-at
    price, an Options & Pricing row (Private), and the layout image. A sold plan
    uses `floorplan-modal--sold` and prints no dollar. The card fine print says
    rates are per person/per bed; the pin puts that in `params.note`. Plain HTTP.
    """
    return university_partners_rows(HX.fetch(url), url, params)


HX.EXTRACTORS["university_partners_plans"] = university_partners_plans
