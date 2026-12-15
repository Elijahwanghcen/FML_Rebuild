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
"""
import html as _html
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


def entrata_fp_cards(url, params):
    import lxml.html
    h = _fetch_or_render(url, "fp-")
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


def _pdf_text(url, first=None, last=None):
    """Text layer of a PDF (`pdftotext -layout`, Homebrew poppler), OCR (_pdf_ocr_text) when the PDF has none. A
    response that is not a PDF (a 404 page) raises, so a moved file is a failure, not an empty read."""
    import shutil
    data = _fetch_bytes(url)
    if not data.startswith(b"%PDF"):
        raise ValueError(f"not a PDF: {url}")
    if not shutil.which("pdftotext"):
        return _pdf_ocr_text(url, first, last)
    d = _tf.mkdtemp()
    pdf = _os.path.join(d, "f.pdf")
    open(pdf, "wb").write(data)
    cmd = ["pdftotext", "-layout"] + (["-f", str(first)] if first else []) + (["-l", str(last)] if last else [])
    r = _sp.run(cmd + [pdf, "-"], capture_output=True, text=True, timeout=120)
    return r.stdout if (r.stdout or "").strip() else _pdf_ocr_text(url, first, last)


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


def _page_text(u, params):
    from webtext import to_text
    mode = params.get("fetch") or "http"
    if mode == "pdf_ocr":
        return _pdf_ocr_text(u, params.get("pdf_first_page"), params.get("pdf_last_page")), ""
    if mode == "pdf_text":         # third pass 2026-12-14: PDF with a text layer (OCR only when it has none)
        return " ".join(_pdf_text(u, params.get("pdf_first_page"), params.get("pdf_last_page")).split()), ""
    if mode == "render":
        h = _rendered(u)
    elif mode == "auto":           # plain HTTP, the rendered page when the fetch fails (403) or lacks params.need
        h = _fetch_or_render(u, params.get("need") or "<")
    else:
        h = HX.fetch(u)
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


def text_rows(url, params):
    """Configurable page-text reader for small sites that print prices as prose or simple cards (second-pass sources,
    2026-12-14). Like text_regex (same pattern spec: regex with named groups name / beds / baths / sqft / price /
    price_hi / concession, run over the page text with whitespace collapsed), plus what those sources needed:
      params.fetch        "http" (default), "render" (shared browser), "auto" (HTTP, rendered page on 403 or when
                          params.need is missing) or "pdf_ocr" (pdftoppm + tesseract on a PDF with no text layer)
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
        ld = _jsonld_plans(h) if params.get("jsonld_merge") else {}
        for p in params["patterns"]:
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


for _f in (text_rows, sierra_idx_listings, weichert_listings, realtor_unit_pages, udr_floorplans, resman_portal,
           rates_table_rows, krg_units):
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
# | camden_next          | camdenliving.com available-apartments __NEXT_DATA__, one row per plan (base + total)    |
# ---------------------------------------------------------------------------------------------------------------------
import threading as _threading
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
    one ("1st FULL MONTH RENT FREE!!!"). One listed_unit row per unit; none -> one "(no active listings)" row."""
    import lxml.html
    portal = (params.get("portal") or url).rstrip("/")
    page = portal if portal.endswith("/listings") else portal + "/listings"
    h = HX.fetch(page)
    root = lxml.html.fromstring(h)
    match = params.get("address_match") or []
    rows, seen, n = [], set(), 0
    for c in root.xpath(f"//div[{_cls('listing-item')}]"):
        addr = _t(_first(c, f".//*[{_cls('js-listing-address')}]"))
        if not addr:
            continue
        n += 1
        if not _addr_matches(addr, match) or _addr_norm(addr) in seen:
            continue
        seen.add(_addr_norm(addr))
        facts = {}
        for d in c.xpath(f".//div[{_cls('detail-box__item')}]"):
            facts[_t(_first(d, ".//dt")).lower()] = _t(_first(d, ".//dd"))
        price = _num_or_blank(facts.get("rent", ""))
        bb = facts.get("bed / bath", "")
        title = _t(_first(c, f".//*[{_cls('js-listing-title')}]"))
        promo = title if re.search(r"free|\boff\b|special|discount", title, re.I) else ""
        cc = HX.parse_concession(promo) if promo else ("", "")
        avail = facts.get("available", "")
        rows.append(HX._row(unit_or_floorplan_label=_addr_label(addr), beds=_bed_norm(bb) or _beds(bb), baths=_baths(bb),
                            sqft=facts.get("square feet", "").replace(",", ""), base_rent=price,
                            price_basis="listed_unit" if price != "" else "", concessions_raw=promo,
                            concessions_type=cc[0], concessions_value=cc[1],
                            availability="; ".join(x for x in ["listed unit (price for this unit only)",
                                                                f"available {avail}" if avail else "",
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


for _f in (sierra_idx_feed, appfolio_units, propertyware_listings, sevenrent_units, combined_listings, camden_next):
    HX.EXTRACTORS.setdefault(_f.__name__, _f)


def realpage_oll(url, params):
    """RealPage Online Leasing floor-plan search (oll-leasing.<pmc>.com/oll/?siteId=N#!/oll/search-floorplan; The Deco,
    OSU 2026-12-14, Loft Living). Angular app behind DataDome that takes 20-60 s to draw; plain HTTP and render.js get
    "Loading...", so dom_realpage_oll.js waits for the cards in the shared scrape Chrome (which passes the DataDome
    interstitial on its own; never solve a CAPTCHA). One row per plan: name, beds | baths | sqft, "$X*" or "$X - $Y*"
    (advertised from / range for the move-in date the app defaults to), "(N) Available" or "Check Availability", and the
    plan image (capi.myleasestar.com/v2/dimg/<id>/320x320 -> 1000x1000). Plans with no image show "Image not found"."""
    import os, subprocess
    from pathlib import Path
    npm_root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    r = subprocess.run(["node", str(Path(__file__).resolve().parent / "dom_realpage_oll.js"), url], capture_output=True,
                       text=True, timeout=200, env={**os.environ, "NODE_PATH": npm_root})
    try:
        cards = json.loads(r.stdout or "[]")
    except ValueError:
        cards = []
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
