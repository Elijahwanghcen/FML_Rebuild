"""Platform adapters for floor plans + rent: find the leasing platform's own data feed and read it.

Why this exists (UT audit, 2026-11-16): the first rebuild read only the floor-plans page TEXT through an LLM and
got 1,474 rows where the legacy UT scraper got 2,396. The page text misses listings because
  - the plans are not in the HTML at all: a widget loads them after the page opens (Repli360/RRAC, Knock,
    RentCafe, RealPage, SightMap, Yugo, Entrata). A plain fetch that returns >400 chars of menu text was accepted
    as "the page", so the widget never ran.
  - the plans sit in a <script> JSON block or a JSON API (ACC lightning, wp-json Entrata, jd-fp, Duda collections,
    RealPage CMS proxy). to_text() drops every <script>.
  - one plan has many rows (rate tiers, room types, each available unit). An LLM asked for "floor plans" returns
    one row per plan, and long pages are cut at 30k chars.
So: detect the feed from markers in the raw HTML, build the adapter's parameters automatically, call the legacy
extractor (reference/legacy_ut_scraper/extractors - deterministic, no LLM), and only fall back to the LLM read
when no adapter returns rows.

Adding a platform: add a rule to detect() (marker regex -> backend + params). Site-specific parsers that only fit
one manager's website go in HOST_ADAPTERS or the campus config key "listing_adapters": {"host": "backend"}.
"""
import json, os, re, subprocess, sys
from pathlib import Path
from urllib.parse import urlparse
from common import ROOT, norm_name, is_ils, is_locator

LEGACY = ROOT / "reference" / "legacy_ut_scraper" / "extractors"
sys.path.insert(0, str(LEGACY))
import http_extractors as HX  # noqa: E402
from common import UA as _UA  # noqa: E402
HX.UA = _UA   # http_extractors.py is a byte copy with a Chrome/126 UA that SiteGround now refuses (common.UA)

DOM_JS = LEGACY / "dom_extract.js"
VERSION = 11         # bump when detection/adapters change: cached listings.json with a lower version is redone
                     # 10 (11-24): plan-image post-pass (plan_images.py), jsonld_floorplans, elementor_fp_posts
                     # 11 (12-15): post_fallbacks (price_fallback.py): one hop, range fallback, no_public_pricing evidence

# Leasing platforms that publish a machine-readable feed. If one is fingerprinted and no adapter returned rows,
# the building is flagged in the QC report (a parser is missing or the markers changed).
FEED_MARKERS = [
    ("acc_lightning", r"/api/lightning/floorplans/\d+"),
    ("repli360", r"rrac_|rracfloorplan|repli360"),
    ("sightmap", r"sightmap\.com/(?:embed|app/api)"),
    ("knock", r"knockdoorway|doorway\.knck\.io|doorway-api\.knockrentals"),
    ("realpage_cms", r"cmssitemanager/callback\.aspx"),
    ("realpage", r"realpage|rp-fp|leasestar|onesite"),
    ("rentcafe", r"window\.ysi|rentcafe|cdngeneral"),
    ("entrata", r"entrata|prospectportal"),
    ("jonah", r"jd-fp"),
    ("appfolio", r"appfolio"),
    ("g5", r"g5marketingcloud|g5-assets|g5cdn"),
    ("yugo", r"product-tile[^>]{0,200}data-gtm-name|yugo\.com/en-us/global"),
    ("landmark", r"themes/landmark-"),
    ("fp_units_modal_v2", r"floor-plan-units-modal-v2"),
    ("jsonld_floorplan", r'"@type"\s*:\s*"floorplan"'),
    ("elementor_fp_posts", r"type-floor_plans"),
    ("leaseleads_terms", r"data-ll-floor-plan-lease-terms"),
    ("gmh_floorplans", r"wp-json/gmh-student/floorplans"),
]

# Parsers written for one manager's site layout. Host -> backend. Campus config "listing_adapters" adds to this.
HOST_ADAPTERS = {
    "uptownrealtyaustin.com": "uptown_realty", "spearheadproperties.com": "spearhead_static",
    "resolutereco.com": "resolute_static", "9hundred.com": "ninehundred_static",
    "liveatsangabrielsquareaustin.com": "sgs_static", "villasonnueces.com": "mmc_ajax",
    "villasatsangabriel.com": "vsg_static", "villason26.com": "vnue_grid_static",
    "theballparkaustin.com": "ballpark_static", "westsidegroup.com": "westside_prose",
    "24longview.com": "webflow_product7", "grandmarcaustin.com": "webflow_cms_floorplans",
    "rambleratx.com": "rambler_lvbode",
    "thesinclairut.com": "sinclair_wp", "riseatwestcampus.com": "rise_units",
}
DOM_BACKENDS = {"rentcafe_cards", "entrata_pp", "landmark", "rambler_lvbode", "sinclair_wp", "repli360", "jonah_fp", "yugo", "ion_wp",
                "rentcafe_ysi", "rise_units", "villas_wp", "gogetter_wc_floorplans", "g5_sniff", "realpage_sniff"}
UNIT_PRICED = {"rentpress_embed", "buildium_search", "appfolio_listings", "duda_appfolio_feed", "uptown_realty", "pella_search",
               "rentengine_rendered", "westside_page", "rentable_units"}
_acc_cache = {}      # list_id -> API json (shared by sister buildings on one ACC page)


def _host(u):
    return urlparse(u or "").netloc.lower().replace("www.", "")


def _https(u):
    return re.sub(r"^http://", "https://", u or "")


def _toks(s):
    return {re.sub(r"(?<=\d)(st|nd|rd|th)$", "", t) for t in re.findall(r"[a-z0-9]+", (s or "").lower())}


def _addr_match(b):
    """Strings an address-filtered portal row must contain: '2812 rio grande' style street + the building name."""
    out = [b["canonical_name"]]
    m = re.match(r"\s*(\d+)\s+((?:[NSEW]\.?\s+|West\s+|East\s+|North\s+|South\s+)?)([A-Za-z0-9]+(?:\s+[A-Za-z]+)?)", b.get("address") or "")
    if m:
        out.append(f"{m.group(1)} {m.group(3)}".strip())
        out.append(f"{m.group(1)} {m.group(2).strip()[:1]} {m.group(3)}".replace("  ", " ").strip())
    return [x for x in dict.fromkeys(out) if x]


def acc_locations(list_id):
    if list_id not in _acc_cache:
        _acc_cache[list_id] = json.loads(HX.fetch(f"https://www.americancampus.com/api/lightning/floorplans/{list_id}"))
    locs = set()
    for t in _acc_cache[list_id].get("Terms", []):
        for a in t.get("Attributes", []):
            locs.update((a.get("Filters") or {}).get("LocationFilter") or [])
    return sorted(locs)


def acc_pick_location(list_id, names):
    """A multi-building ACC community (The Block) lists every building on one feed, split by LocationFilter.
    Pick the filter whose words all appear in this building's name. None = single-building feed (take all)."""
    locs = acc_locations(list_id)
    if len(locs) < 2:
        return None, locs
    best = None
    for loc in locs:
        lt = _toks(loc.split("_", 1)[-1])
        for n in names:
            if lt and lt <= _toks(n) and (best is None or len(lt) > best[0]):
                best = (len(lt), loc)
    return (best[1] if best else "NO_MATCH"), locs


def detect(b, meta, html_by_kind, cfg):
    """Return ordered adapter candidates [{backend, url, params, why}] from markers in the crawled HTML."""
    pages = meta.get("pages", {})
    fp_url = pages.get("floorplans") or pages.get("home") or meta.get("seed") or b.get("website")
    if not fp_url:
        return []
    blob = "\n".join(html_by_kind.values())
    low = blob.lower()
    names = [b["canonical_name"]] + list(b.get("aliases") or [])
    host = _host(fp_url)
    origin = f"https://{urlparse(fp_url).netloc}"
    c = []
    add = lambda backend, url, params, why: c.append({"backend": backend, "url": url, "params": params or {}, "why": why})

    hosts = {**HOST_ADAPTERS, **(cfg.get("listing_adapters") or {})}
    page_level = {"uptown_realty", "spearhead_static", "resolute_static", "westside_prose"}
    for u in [fp_url] + [pages[k] for k in pages if k.startswith(("alt", "home"))]:
        h = _host(u)
        if h in hosts:
            # page_level parsers read the building's own page; the rest read that site's floor-plans page
            fpu = next((pages[k] for k in pages if _host(pages[k]) == h and re.search(r"floor-?plans?", pages[k], re.I)), u)
            add(hosts[h], _https(u if hosts[h] in page_level else fpu), {}, f"host {h}")
            break

    m = re.search(r"/api/lightning/floorplans/(\d+)", blob)
    if m:
        loc, locs = acc_pick_location(int(m.group(1)), names)
        if loc != "NO_MATCH":
            add("acc_lightning", fp_url, {"list_id": int(m.group(1)), **({"location_filter": loc} if loc else {})}, "ACC lightning API id in page")
    if "wp-content" in low or "wp-json" in low:
        api = f"{origin}/wp-json/theme/entrata/v1/floor-plans"
        try:
            j = json.loads(HX.fetch(api))
            if j:
                add("wp_entrata_json", fp_url, {"api_url": api}, "wp-json entrata endpoint answers")
        except Exception:
            pass
        if "gmh-student" in low:
            gmh = f"{origin}/wp-json/gmh-student/floorplans/categories"
            try:
                j = json.loads(HX.fetch(gmh))
                if j:
                    add("wp_entrata_json", fp_url, {"api_url": gmh}, "GMH floorplans categories (not the theme entrata path)")
            except Exception:
                pass
    # LeaseLeads JSON is parsed by the synced villas_wp DOM extractor (FML_Data a953774).
    # Do not also schedule leadeleads_terms here: an HTTP skim returns fewer rows and
    # would skip the DOM parser once any priced row exists.
    if "collegehouses.org" in (fp_url or ""):
        house = re.sub(r"(?i)\b(the|house|co-?op)\b", " ", b.get("canonical_name") or "")
        house = " ".join(house.split())
        add("collegehouses_rates", "https://collegehouses.org/rates/", {"house": house.split()[0] if house else b.get("canonical_name")},
            "college houses shared rates page; params.house picks the block")
    if re.search(r"housing\.utexas\.edu", fp_url or ""):
        if "nueces-rates" in fp_url or "2400-nueces" in fp_url:
            add("ut_housing_nueces", fp_url, {}, "dedicated Nueces rate table")
        elif "dobie" in fp_url:
            add("ut_housing_dobie", fp_url, {}, "dedicated Dobie articles")
        else:
            add("ut_rates_table", fp_url, {}, "UT housing Type/Rate table")
    if re.search(r"cmssitemanager/callback\.aspx", low):
        add("realpage_cms_proxy", _https(fp_url), {}, "RealPage CMS proxy callback in page")
    m = re.search(r"sightmap\.com\\?/embed\\?/([a-z0-9]+)", low)
    if m:
        try:
            e = HX.fetch(f"https://sightmap.com/embed/{m.group(1)}")
            a = re.search(r"https://sightmap\.com/app/api/v1/[a-z0-9]+/sightmaps/\d+", e.replace("\\/", "/"))
            if a:
                add("sightmap", fp_url, {"api_url": a.group(0)}, "SightMap embed -> unit API")
        except Exception:
            pass
    m = re.search(r"doorway-api\.knockrentals\.com/v1/property/(\w+)", blob) or \
        re.search(r"knockDoorway\.init\(\s*'[^']*'\s*,\s*'community'\s*,\s*'(\w+)'", blob)
    if m:
        add("knock_doorway", fp_url, {"property_id": m.group(1)}, "Knock doorway id in page")
    if "jd-fp" in low:
        add("jonah_detail_json", _https(fp_url), {}, "Jonah jd-fp markers")
    # 2026-11-25 A&M rescue of saved-HTML buildings (all plain HTTP):
    if "lv-master-template-theme" in low:
        add("lv_fp_ajax", fp_url, {}, "Landmark lv-master-template: cards from admin-ajax fp_submit_search")
    if "leaseleadsembed(" in low or "embed.leaseleads.co/" in low:
        add("leaseleads_embed", fp_url, {}, "LeaseLeads iframe: floorPlans JSON (Referer = property site)")
    if '"$inventory"' in low and '"models":[{' in low:
        add("inventory_models", fp_url, {}, "$inventory models JSON on /models")
    if "data-floorplan-price" in low and "rentcafe" in low:
        add("rentcafe_cards", fp_url, {}, "RentCafe oculus cards (data-floorplan-*), headless; plain HTTP is walled")
    if "beswifty-core" in low or "swifty_floorplan_section_details_with_ajax" in low:
        add("swifty_fp_ajax", fp_url, {}, "beSwifty: cards from admin-ajax swifty_floorplan_section_details_with_ajax")
    if "floor-plan-units-modal-v2" in low:
        add("fp_units_modal_v2", fp_url, {}, "units-modal-v2 component")
    m = re.search(r"SiteAlias:\s*'(\w+)'", blob)
    if m and "appfolio-listings" in low:
        add("duda_appfolio_feed", fp_url, {"feed_url": f"{origin}/rts/collections/public/{m.group(1)}/runtime/collection/appfolio-listings/query-data?pageSize=100",
                                           "address_match": _addr_match(b)}, "Duda AppFolio collection")
    for u in [fp_url, b.get("website") or ""]:
        if ".managebuilding.com" in u:
            add("buildium_search", _https(u), {"address_match": b.get("address_match") or []}, "Buildium portal")
            break
    if b.get("appfolio_portal"):
        add("appfolio_listings", fp_url, {"portal": b["appfolio_portal"], "address_match": b.get("address_match") or _addr_match(b)},
            "AppFolio portal from resolutions")
    for m in dict.fromkeys(re.findall(r"(?<![a-z0-9.-])((?!www\.)[a-z0-9-]+)\.appfolio\.com", low)):
        if m in ("images", "cdn", "www", "passport", "help"):
            continue
        add("appfolio_smart", fp_url, {"portal": f"https://{m}.appfolio.com", "names": names[:3],
                                        "lat": b.get("lat"), "lng": b.get("lng"), "street": _street_key(b.get("address"))},
            f"AppFolio portal {m} (property filter / 150 m / same street)")
    if "webflow" in low and "w-dyn-item" in low:
        add("webflow_cms_floorplans", fp_url, {}, "Webflow CMS list")

    m = re.search(r"https://app\.repli360\.com/admin/rrac-website-script/[A-Za-z0-9=]+", blob)
    if m:
        add("repli360_feed", fp_url, {"script_url": m.group(0)}, "Repli360 widget script -> template-render feed")
    # browser (Playwright) parsers - only where the markers say the layout is there
    dom = [("repli360", r"rrac_|rracfloorplan"), ("landmark", r"themes/landmark-"),
           ("yugo", r"product-tile"), ("villas_wp", r"floor-plan-card"),
           ("rambler_lvbode", r"class=\"[^\"]*card floorplan"), ("sinclair_wp", r"room-type-content"),
           ("ion_wp", r"fp-option-rates"), ("gogetter_wc_floorplans", r"floorplan-cards"),
           ("rise_units", r"unit-detail-modal"), ("rentcafe_ysi", r"window\.ysi|fp-container|rentcafe\.com"),
           ("g5_sniff", r"g5marketingcloud|g5-assets|g5cdn"),
           ("entrata_pp", r"entrata|prospectportal|fp-card|fp-data-wrapper|fp-grid-item|floorplan-item"),
           ("realpage_sniff", r"realpage|rp-fp|leasestar")]
    if "floorplanslist" in low or "show-inclusive-fee-button" in low or 'id="fp-container-' in low or \
            ("resource.rentcafe.com" in low and 'class="card-title' in low):
        rd = cfg["dir"] / "raw" / meta.get("slug", "")
        add("rentcafe_inline", fp_url, {"html_files": [repo_rel(rd / f"{k}.html") for k in ("floorplans", "floorplans2", "fingerprint", "home")]},
            "RentCafe page data (ysi JSON / fee buttons / fp-container cards)")
    if re.search(r'"@type"\s*:\s*"floorplan"', low):
        rd1 = cfg["dir"] / "raw" / meta.get("slug", "")
        add("jsonld_floorplans", fp_url, {"html_files": [repo_rel(rd1 / f"{k}.html") for k in ("floorplans", "floorplans2", "home")]},
            "schema.org FloorPlan JSON-LD (name, size, beds, baths, layoutImage)")
    if "type-floor_plans" in low:
        rd2 = cfg["dir"] / "raw" / meta.get("slug", "")
        add("elementor_fp_posts", fp_url, {"html_files": [repo_rel(rd2 / f"{k}.html") for k in ("floorplans", "floorplans2", "home")]},
            "WordPress Elementor 'floor_plans' post cards")
    if re.search(r'"@type"\s*:\s*"offer"', low):
        rd0 = cfg["dir"] / "raw" / meta.get("slug", "")
        add("jsonld_offers", fp_url, {"html_files": [repo_rel(rd0 / f"{k}.html") for k in ("floorplans", "floorplans2", "fpdetail", "home")]},
            "schema.org JSON-LD Offers in page")
    if re.search(r"(reslife|housing)\.[a-z]+\.edu/", fp_url or ""):
        # university rate page shared by every hall: pick this building's section by name
        nm = [re.sub(r"(?i)\b(apartments?|the|hall|of|at)\b", "", n).strip() for n in names]
        add("university_rates", fp_url, {"section_names": [x for x in nm if len(x) > 3],
                                         "html_files": [repo_rel(cfg["dir"] / "raw" / meta.get("slug", "") / "floorplans.html")]},
            "university housing rate table, section by building name")
    # Entrata ProspectPortal: the plans live on /<city>/<property-slug>/(student|conventional)/, not on the marketing
    # "Floor Plans" page. The legacy UT scraper always pointed entrata_pp there (1883atx.com/austin/1883-at-cameron/student/).
    # Only portal links whose slug shares a word with the building name count (sites carry template links to other
    # properties: Scandia's page linked an Indianapolis portal).
    # FML_scraper (Noble 2500): the marketing page embeds the Entrata portal in an <iframe>; read the iframe's page
    for m in re.finditer(r"""<iframe[^>]+src=["']([^"']*(?:prospectportal\.com|/Apartments/module/|entrata\.)[^"']*)["']""", blob, re.I):
        u = m.group(1).split("#")[0]
        if "application" not in u.lower() and "login" not in u.lower():
            add("entrata_pp", _https(u), {}, "Entrata portal in an iframe on the marketing page")
            break
    portals = entrata_portals(blob, fp_url, names, [cfg.get("city", "")] + [c if isinstance(c, str) else c.get("name", "")
                                                                          for c in cfg.get("neighbor_cities", [])])
    if portals:
        add("entrata_pp", portals[0], {"extra_urls": portals[1:3]} if len(portals) > 1 else {}, "Entrata portal path /<city>/<slug>/student|conventional/")
    for backend, rx in dom:
        if re.search(rx, low) and not any(x["backend"] == backend for x in c):
            if backend == "realpage_sniff" and any(x["backend"] == "realpage_cms_proxy" for x in c):
                continue
            prm = {}
            if backend == "yugo":
                # tiles carry the residence's short name ("Apex"), which is the page title before the "|"
                t = re.search(r"<title>\s*([^|<]+?)\s*\|", html_by_kind.get("floorplans") or html_by_kind.get("home") or "")
                prm = {"gtm_name": t.group(1)} if t else {}
            add(backend, fp_url, prm, f"marker /{rx[:28]}/")
    return c


def buildium_search(url, params):
    """Buildium / ManageBuilding public ApartmentSearch page: the page embeds every listing as a list of
    {"Key","Value"} pairs. One manager portal usually lists many buildings: keep rows whose address/building name
    contains one of params["address_match"] (street names or numbers). No match list = keep all (portal is the
    building's own)."""
    import html as _h
    origin = re.match(r"(https://[^/]+)", url).group(1)
    page = HX.fetch(f"{origin}/Resident/PublicPages/ApartmentSearch.aspx")
    i = page.find('"Listings":[[')
    if i < 0:
        return []
    depth, j = 0, i + len('"Listings":')
    for k in range(j, len(page)):
        depth += page[k] == "["; depth -= page[k] == "]"
        if depth == 0:
            break
    rows, match = [], [m.lower() for m in params.get("address_match") or []]
    for lst in json.loads(page[j:k + 1]):
        d = {x["Key"]: _h.unescape(str(x.get("Value") or "")) for x in lst}
        where = " ".join([d.get("buildingname", ""), d.get("propertyname", ""), d.get("mapLink", "").replace("+", " ")]).lower()
        if match and not any(m in where for m in match):
            continue
        beds = re.match(r"(\d+)", d.get("bedtypedesc", "")) or (re.search(r"studio", d.get("bedtypedesc", ""), re.I) and "0")
        baths = re.match(r"([\d.]+)", d.get("bathtypedesc", ""))
        rows.append(HX._row(unit_or_floorplan_label=f"{d.get('buildingname') or d.get('propertyname')} - {d.get('unittype', '')}".strip(" -"),
                            beds=(beds.group(1) if hasattr(beds, "group") else beds) or "", baths=baths.group(1) if baths else "",
                            sqft=d.get("squarefootage") or "", base_rent=HX._num(d.get("listingrent")) or "", price_basis="base",
                            availability=("available " + d["availabilitydate"]) if d.get("availabilitydate") else "",
                            price_status="listed" if HX._num(d.get("listingrent")) else "not_publicly_listed"))
    return rows


HX.EXTRACTORS["buildium_search"] = buildium_search


PORTAL = re.compile(r"""href=["']([^"'#?]*/[a-z0-9-]+/[a-z0-9-]+/(?:student|conventional)/?)["']""", re.I)
NAME_STOP = {"the", "at", "on", "of", "and", "apartments", "apartment", "apts", "student", "living", "college", "station",
             "austin", "bryan", "condos", "townhomes", "new", "tx"}


def entrata_portals(blob, base, names, cities=()):
    from urllib.parse import urljoin
    want = {t for n in names for t in _toks(n)} - NAME_STOP
    out = []
    for m in PORTAL.finditer(blob):
        u = urljoin(base, m.group(1))
        if not u.endswith("/"):
            u += "/"
        slug = urlparse(u).path.strip("/").split("/")[-2]
        city_segs = " ".join(urlparse(u).path.strip("/").split("/")[:-2]).replace("-", " ").lower()
        if cities and not any(c.lower() in city_segs for c in cities):
            continue                # portal for the same brand in another city (Scandia -> /indianapolis/)
        if want & (_toks(slug.replace("-", " ")) - NAME_STOP) and u not in out:
            out.append(u)
    # the property's own domain first, then *.prospectportal.com / entrata.<domain>
    out.sort(key=lambda u: ("prospectportal" in u or "//entrata." in u, len(u)))
    return out


PROFILE = os.path.expanduser("~/.fml_dom_profile")
HEADED_OK = os.environ.get("FML_ALLOW_HEADED", "1") == "1"   # set 0 on a machine with no display


# Rebuild-owned DOM scripts, kept out of the synced FML_Data dom_extract.js
REBUILD_DOM_JS = {"rentcafe_cards": Path(__file__).resolve().parent / "dom_rentcafe_cards.js"}


def _dom(cand, env_extra):
    npm_root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    script = REBUILD_DOM_JS.get(cand["backend"], DOM_JS)
    # ua_preload.js swaps the byte-copied dom_extract.js's Chrome/126 UA for common.UA (FML_UA)
    proc = subprocess.run(["node", "--require", str(Path(__file__).resolve().parent / "ua_preload.js"), str(script),
                           cand["backend"], cand["url"], json.dumps(cand["params"])],
                          capture_output=True, text=True, timeout=480,
                          env={**os.environ, "NODE_PATH": npm_root, **env_extra})
    j = _dom_json(proc.stdout, proc.stderr)
    rows = j.get("rows") or []
    if not rows and cand.get("backend") == "rentcafe_cards" and j.get("text") and j.get("status") != "blocked_bot_wall":
        rows = rentcafe_heading_rows(j["text"])
        if rows:
            j["status"] = "ok"
    return rows, j.get("status", "ok")


def _dom_json(stdout, stderr):
    """Last JSON line from a DOM script. Empty stdout is a crashed node process, not a parse of floor plans."""
    lines = [ln for ln in (stdout or "").splitlines() if ln.strip()]
    if not lines:
        err = " ".join((stderr or "").split())
        return {"status": f"error: {(err or 'no output')[:180]}", "rows": []}
    try:
        return json.loads(lines[-1])
    except json.JSONDecodeError:
        return {"status": f"error: {lines[-1][:180]}", "rows": []}


def repo_rel(path):
    """Path as stored in listing_config.json: relative to the repo root, so a config works on any checkout."""
    try:
        return str(Path(path).resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def _abs_params(params):
    """Resolve repo-relative params.file / params.page_file / params.html_files against ROOT.

    Configs store repo-relative paths. A path copied from Elijah's Mac
    (`/Users/elijahwangchen/FML_rebuild/...`) is rewritten onto this checkout
    so a Linux run does not treat the file as missing. page_file is the single-file
    form of a checked-in chrome_pages capture (realpage_oll); html_files is the list form."""
    from listing_post import resolve_repo_file
    params = dict(params or {})
    if isinstance(params.get("file"), str):
        params["file"] = resolve_repo_file(params["file"])
    if isinstance(params.get("page_file"), str):
        params["page_file"] = resolve_repo_file(params["page_file"])
    if params.get("html_files"):
        params["html_files"] = [resolve_repo_file(f) for f in params["html_files"]]
    return params


def _checked_in_page(params):
    """Repo chrome_pages path from params.page_file or params.html_files, if the file is on disk."""
    from listing_post import is_checked_in_chrome_page, resolve_repo_file
    params = params or {}
    cands = []
    if params.get("page_file"):
        cands.append(params["page_file"])
    cands.extend(params.get("html_files") or [])
    for raw in cands:
        if not is_checked_in_chrome_page(raw):
            continue
        path = raw if os.path.isabs(str(raw)) else resolve_repo_file(raw)
        if os.path.isfile(path):
            return path
    return ""


def _jsdom_node_path():
    dest = os.environ.get("FML_JSDOM_PATH") or "/tmp/fml-jsdom/node_modules"
    if (Path(dest) / "jsdom").is_dir():
        return dest
    root = "/tmp/fml-jsdom"
    subprocess.check_call(["npm", "install", "--prefix", root, "jsdom@25", "--silent"])
    return root + "/node_modules"


def _parse_saved_dom(backend, html_path, page_url):
    """Same parser dom_extract.js runs in the browser, against a checked-in capture. No Chrome."""
    runner = Path(__file__).resolve().parent / "fixtures" / "run_dom_html.js"
    env = {k: v for k, v in os.environ.items() if k != "NODE_OPTIONS"}
    env["NODE_PATH"] = _jsdom_node_path()
    out = subprocess.check_output(
        ["node", str(runner), backend, str(html_path), page_url or ""],
        env=env, text=True)
    return json.loads(out).get("rows") or []


def _siteground_captcha(url):
    """True when plain HTTP gets SiteGround's 202 sgcaptcha shell (no interactive check was solved)."""
    import urllib.error
    import urllib.request
    from common import UA
    if not url:
        return False
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            code, body = r.status, r.read(4096)
    except urllib.error.HTTPError as e:
        code, body = e.code, (e.read(4096) if e.fp else b"")
    except Exception:
        return False
    text = body.decode("utf-8", "replace")
    return code == 202 and "sgcaptcha" in text


def _apply_lease_window(url, params):
    """Entrata student pages default to whichever lease term is first in the select. StateHouse Varsity's first
    option became Spring Semester and the HTML then contains one plan; Annual is the next-year term the 2026-12-14
    scrape priced (13 plans). params.lease_window is that option's label ("Annual"). The option value is read from
    the live page and appended as lease_start_window_id. A page that has no such option keeps the given URL."""
    want = str((params or {}).get("lease_window") or "").strip()
    if not want or "lease_start_window_id=" in (url or ""):
        return url
    try:
        html = HX.fetch(url)
    except Exception:
        return url
    m = re.search(r'<option value="(\d+)">\s*' + re.escape(want) + r'\b', html or "", re.I)
    if not m:
        return url
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}lease_start_window_id={m.group(1)}"


def _run(cand):
    """Run one adapter. Browser adapters that hit a Cloudflare wall are retried the way the legacy scraper got
    through: (1) headless, (2) headless with a persistent profile (clearance cookie survives between runs),
    (3) a visible browser with that profile. Interactive CAPTCHAs are never solved; those stay blocked and are
    flagged for a hand-saved rescue file (data/<campus>/rescues/<objectID>.json)."""
    from common import site_enabled
    if not site_enabled(cand.get("url") or "")[0]:      # permission switch (data/site_permissions.json)
        return [], "site_disabled"
    backend = cand["backend"]
    cand = dict(cand, params=_abs_params(cand.get("params")))
    if backend == "entrata_pp" and (cand.get("params") or {}).get("lease_window"):
        cand = dict(cand, url=_apply_lease_window(cand.get("url") or "", cand.get("params")))
    # Gogetter on SiteGround: plain HTTP is a 202 /.well-known/sgcaptcha/ shell with no cards.
    # A checked-in chrome_pages capture (the page after Chrome's own non-interactive check)
    # is parsed with the same gogetter reader. The captcha is not solved here.
    if backend == "gogetter_wc_floorplans":
        cap = _checked_in_page(cand.get("params"))
        if cap and _siteground_captcha(cand.get("url") or ""):
            rows = _parse_saved_dom(backend, cap, cand.get("url") or "")
            return rows, "ok" if rows else "no_rows"
    try:
        if backend in DOM_BACKENDS:
            rows, status = [], "not_run"
            ladder = [{}, {"DOM_PROFILE": PROFILE}] + ([{"DOM_PROFILE": PROFILE, "DOM_HEADED": "1", "DOM_CHALLENGE_WAIT_S": os.environ.get("FML_SOLVE_WAIT_S", "300")}] if HEADED_OK else [])
            if os.environ.get("FML_STOP_AT_CHALLENGE") == "1":     # opt-in (Elijah, 2026-12-15): one load, no wait, no retry
                ladder = [{"DOM_CHALLENGE_WAIT_S": "0"}]
            for i, env in enumerate(ladder):
                if "DOM_PROFILE" in env:
                    # Chrome allows one process per profile directory; the build runs 6 threads. Take turns.
                    import fcntl
                    with open(PROFILE + ".lock", "w") as lk:
                        fcntl.flock(lk, fcntl.LOCK_EX)
                        rows, status = _dom(cand, env)
                else:
                    rows, status = _dom(cand, env)
                if status != "blocked_bot_wall":
                    if i:
                        status = f"{status} (after cloudflare retry {i})"
                    break
            return rows, status
        rows = HX.EXTRACTORS[backend](cand["url"], cand["params"])
        return rows or [], "ok" if rows else "no_rows"
    except Exception as e:
        return [], f"error: {str(e)[:120]}"


def _keep_discovered_row(row):
    """Drop blank labels. Keep an explicit unlisted placeholder (`(no public pricing...)`)."""
    from listing_post import keep_row
    return keep_row(row)


def leadeleads_terms(url, params):
    """Read LeaseLeads `data-ll-floor-plan-lease-terms` JSON. The old `.floor-plan-card` DOM parser matches nothing on these pages."""
    html = ""
    for f in (params or {}).get("html_files") or []:
        try:
            html += Path(f).read_text(errors="replace")
        except OSError:
            pass
    if not html:
        html = HX.fetch(url)
    rows = []
    for m in re.finditer(r"data-ll-floor-plan-lease-terms='(\[.*?\])'", html):
        try:
            terms = json.loads(m.group(1))
        except json.JSONDecodeError:
            continue
        if not isinstance(terms, list) or not terms:
            continue
        window = html[max(0, m.start() - 2000):m.end() + 800]
        name_m = re.search(r'data-ll-floor-plan-name="([^"]+)"', window) or re.search(r"<h[1-4][^>]*>\s*([^<]{2,80}?)\s*</h[1-4]>", window)
        filters = {}
        fm = re.search(r"data-filters='(\{.*?\})'", window)
        if fm:
            try:
                filters = json.loads(fm.group(1))
            except json.JSONDecodeError:
                filters = {}
        term = next((t for t in terms if "annual" in str(t.get("name") or "").lower()), terms[0])
        base = term.get("base_rent")
        total = term.get("price_with_fees")
        if total == base:
            total = ""
        name = (name_m.group(1).strip() if name_m else "") or f"{filters.get('bedrooms', '?')} bed"
        rows.append(HX._row(
            unit_or_floorplan_label=re.sub(r"\s+", " ", name),
            beds=filters.get("bedrooms", ""),
            sqft=filters.get("size_min") or "",
            base_rent="" if base in (None, "") else base,
            total_price_with_mandatory_fees="" if total in (None, "") else total,
            price_basis="base" if base not in (None, "") else "",
            availability=filters.get("available_date") or "See site",
            price_status="listed" if base not in (None, "") else "not_publicly_listed",
        ))
    return rows


HX.EXTRACTORS["leadeleads_terms"] = leadeleads_terms


def headed_rescue(url, params):
    """Rows saved by hand from a real browser.

    Legacy shape: {"source_url", "rows": [legacy rows]}.
    Plan shape from ingest_headed_rescues.py: {"floor_plans": [...], "mode": "split_total"|...}.
    Modes: split_total, base_only, promo_current, installment, unpriced, empty.
    """
    from rescue_prices import units_from_rescue
    d = json.loads(open(params["file"]).read())
    mode = (params or {}).get("mode") or d.get("mode")
    if d.get("floor_plans") or d.get("plans") or mode in ("empty", "marketing", "unpriced"):
        rows = units_from_rescue(d, mode)
        return [HX._row(**{k: v for k, v in r.items() if k in HX._row()}) for r in rows]
    return [HX._row(**{k: v for k, v in r.items() if k in HX._row()}) for r in d.get("rows", [])]


HX.EXTRACTORS["headed_rescue"] = headed_rescue


def jonah_paced(url, params):
    """FML_Data's jonah_detail_json (one detail page per plan, jd-fp-data-script-resource JSON), with the detail pages
    downloaded params.detail_workers at a time (default 3) before the unchanged parser runs on them with no pause.
    Elle West lists 156 plans: one at a time with a 2 s pause took 9 min of a UT run. Same rows; the synced
    extractor file stays a byte copy."""
    import re as _re, time as _t, types
    from concurrent.futures import ThreadPoolExecutor
    workers = int((params or {}).get("detail_workers", 3))
    html = HX.fetch(url)
    base = _re.match(r"(https://[^/]+)", url).group(1)
    slugs = list(dict.fromkeys(m.group(1) for m in _re.finditer(
        r'href="(?:' + _re.escape(base) + r')?/floorplans/([a-z0-9\-]+)/"', html)))

    def get(slug):
        try:
            HX.fetch(f"{base}/floorplans/{slug}/")
        except Exception:  # noqa: BLE001  (the parser skips a page it cannot fetch, as before)
            pass
    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        list(ex.map(get, slugs))
    shim = types.SimpleNamespace(**vars(_t))
    shim.sleep = lambda _s: None
    real_import = __builtins__["__import__"] if isinstance(__builtins__, dict) else __builtins__.__import__
    blt = dict(__builtins__) if isinstance(__builtins__, dict) else dict(vars(__builtins__))
    blt["__import__"] = lambda name, *a, **k: shim if name == "time" else real_import(name, *a, **k)
    f = HX.jonah_detail_json
    g = types.FunctionType(f.__code__, {**f.__globals__, "__builtins__": blt}, f.__name__, f.__defaults__, f.__closure__)
    return g(url, params)


HX.EXTRACTORS["jonah_paced"] = jonah_paced


def _jonah_card_starting_prices(html):
    """Map a Jonah card title to the 'Starting at $X' printed on that card.

    The app JSON can list the plan with a blank rent_min while the card in the same
    document still shows the advertised start. A sitewide 'as low as $609' banner
    is not a card, so only this title/facts/price block counts."""
    out = {}
    pat = re.compile(
        r'jd-fp-card-info__title">([^<]+)</p>\s*<p class="jd-fp-card-info__text">\s*.*?</p>\s*'
        r'<p class="jd-fp-card-info__text"><span><b>([^<]+)</b>',
        re.S)
    for title, price in pat.findall(html or ""):
        amt = HX._num(price)
        name = re.sub(r"\s+", " ", title).strip()
        if name and amt != "" and amt >= HX.MIN_PLAUSIBLE_RENT:
            out[name] = amt
    return out


def jonah_app_json(url, params):
    """Jonah floor-plans page that embeds the inventory in <script id="jd-fp-data-script-app">.

    Elmhurst Village (UCF, 2026-12-18) left RealPage CMS: /Floor-plans.aspx and
    /CmsSiteManager/callback.aspx 404, and https://elmhurstvillage-apts.com/floorplans/ is a Jonah
    Systems page. The listing HTML already holds every available unit (beds, baths, sqft, the
    Total Monthly Leasing Price, the labeled Base Rent, move-in date, floor-plan SVG). One plain
    HTTP read. No per-plan hop. Sites whose prices live only in jd-fp-data-script-resource on each
    detail page stay on jonah_detail_json. When pricingReflectFees is true, rent_min is the total
    monthly price and price_entity.adjusted.low_no_fees is the base rent."""
    from urllib.parse import urljoin
    html = HX.fetch(url)
    m = re.search(r'<script[^>]*id="jd-fp-data-script-app"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        return []
    try:
        data = json.loads(m.group(1))
    except ValueError:
        return []
    origin = re.match(r"(https://[^/]+)", _https(url))
    base = origin.group(1) if origin else url

    def abs_url(path):
        if not path:
            return ""
        return path if str(path).startswith("http") else urljoin(base + "/", str(path).lstrip("/"))

    def prices(obj):
        pe = obj.get("price_entity") or {}
        shown = HX._num(obj.get("rent_min"))
        if shown != "" and shown < HX.MIN_PLAUSIBLE_RENT:
            shown = ""
        fees = pe.get("pricingReflectFees") is True
        base_rent = HX._num((pe.get("adjusted") or {}).get("low_no_fees")) if fees else ""
        if base_rent != "" and base_rent < HX.MIN_PLAUSIBLE_RENT:
            base_rent = ""
        if fees and shown != "":
            return base_rent, shown, "total"
        if shown != "":
            return shown, "", "base"
        return "", "", ""

    def beds_of(v):
        s = str(v if v is not None else "").strip()
        return "0" if re.search(r"studio|efficiency", s, re.I) else s

    def avail(obj, plan=False):
        pe = obj.get("price_entity") or {}
        parts = []
        disp = str(obj.get("available_display") or "").strip()
        if disp:
            parts.append(disp)
        elif plan and obj.get("availability_count") not in (None, ""):
            parts.append(f"{obj.get('availability_count')} available")
        if pe.get("date"):
            parts.append(f"move-in {pe['date']}")
        if pe.get("termDisplay"):
            parts.append(f"term: {pe['termDisplay']}")
        return " — ".join(parts)

    def one(obj, label, image, page):
        base_rent, total, basis = prices(obj)
        return HX._row(
            unit_or_floorplan_label=label,
            beds=beds_of(obj.get("bedrooms")),
            baths=str(obj.get("bathrooms") if obj.get("bathrooms") is not None else ""),
            sqft=str(obj.get("square_feet") or ""),
            base_rent=base_rent, total_price_with_mandatory_fees=total,
            price_basis=basis,
            availability=avail(obj, plan=not obj.get("apartment_number")),
            layout_image_url=image,
            source_url=page or url,
            price_status="listed" if base_rent != "" or total != "" else "not_publicly_listed")

    card_start = _jonah_card_starting_prices(html)
    units = [u for u in (data.get("units") or []) if isinstance(u, dict)]
    if units:
        rows = []
        for u in units:
            title = (u.get("floorplan_title") or u.get("title") or "Floor plan").strip()
            apt = str(u.get("apartment_number") or "").strip()
            if apt:
                label = f"{title} — {apt if apt.startswith('#') else '#' + apt}"
            else:
                label = title
            thumb = (u.get("thumbnail") or {}).get("src") or ""
            rows.append(one(u, label, abs_url(thumb), abs_url(u.get("permalink"))))
        return rows
    rows = []
    for fp in data.get("floorplans") or []:
        if not isinstance(fp, dict):
            continue
        title = (fp.get("title") or "Floor plan").strip()
        img = ""
        slug = fp.get("slug") or ""
        if slug:
            tag = re.search(r'<img[^>]+(?:alt|title)="[^"]*' + re.escape(title) + r'[^"]*floor ?plan[^"]*"[^>]*>', html, re.I)
            if tag:
                sm = re.search(r'(?:data-src|src)="([^"]+)"', tag.group(0))
                img = abs_url(sm.group(1)) if sm else ""
        page = abs_url(f"/floorplans/{slug}/") if slug else url
        row = one(fp, title, img, page)
        # Sterling College Station (2026-12-18): the app JSON lists every plan with
        # rent_min blank and availability_count 0, while the same HTML prints
        # "Starting at $1,209" on the card. Use that figure only when the JSON has
        # no rent, so a plan that already carries rent_min (Elmhurst) is unchanged.
        if row["base_rent"] in ("", None) and row["total_price_with_mandatory_fees"] in ("", None):
            shown = card_start.get(title)
            if shown not in ("", None) and shown >= HX.MIN_PLAUSIBLE_RENT:
                row["base_rent"] = shown
                row["price_basis"] = "base"
                row["price_status"] = "listed"
                note = "starting at, printed on the floor plan card"
                row["availability"] = (row["availability"] + " — " + note).strip(" —") if row["availability"] else note
        rows.append(row)
    return rows


HX.EXTRACTORS["jonah_app_json"] = jonah_app_json


def yugo_rsc(url, params):
    """Yugo's 2026 site (Next.js): the /rooms page embeds every floor plan as JSON in its self.__next_f payload
    (name, bedroomCount, bathroomCount, floorArea, priceFrom, priceBeforeDiscount, available). The FML_Data
    DOM extractor waited for '.product-tile', which the redesign removed (all 4 UT Yugo buildings: no rows 2026-12-11).
    Rows keep that extractor's shape: base_rent = the price shown (after any discount), "was X, now Y" as a concession,
    "SOLD OUT" when not available. Plain HTTP; no browser."""
    html = HX.fetch(url)
    text = ""
    for m in re.finditer(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)', html):
        try:
            text += json.loads(m.group(1))
        except ValueError:
            continue
    rows, seen = [], set()
    for m in re.finditer(r'\{"id":"\d+","name":"[^"]+","(?:bedroomCount|unitCount)".*?"cmsPriceValueFrom":"[^"]*"\}', text):
        try:
            d = json.loads(m.group(0))
        except ValueError:
            continue
        if d["name"] in seen:
            continue
        seen.add(d["name"])
        minor = lambda v: (v.get("amountMinor") / 100 if v.get("amountMinor") is not None else None) \
            if isinstance(v, dict) else v
        price, was = minor(d.get("priceFrom")), minor(d.get("priceBeforeDiscount"))
        fa = d.get("floorArea") or {}
        avail = bool(d.get("available")) and price is not None
        rows.append(HX._row(
            unit_or_floorplan_label=d["name"],
            # "The Sutton - Studio" carries bedroomCount 1 (A&M Apex, 2026-12-13); a studio is 0 beds, as the old extractor had it
            beds=0 if re.search(r"\bstudio\b", d["name"], re.I) else d.get("bedroomCount", ""),
            baths=d.get("bathroomCount", ""), sqft=fa.get("min") or "",
            base_rent=price if avail else "",
            price_basis="base" if avail else "",
            concessions_raw=f"was ${was:,.2f}, now ${price:,.2f}" if avail and was and was > price else "",
            concessions_type="flat_discount" if avail and was and was > price else "",
            concessions_value=str(round(was - price, 2)) if avail and was and was > price else "",
            availability="Available" if avail else "SOLD OUT",
            layout_image_url="",   # imageUrl is a room photo, not a floor plan (the old extractor left this blank too)
            price_status="listed" if avail else "not_publicly_listed"))
    return rows


HX.EXTRACTORS["yugo_rsc"] = yugo_rsc


def _js_array(h, var):
    """Bracket-match a JS array literal assigned to <var> (`ysi.floorplansList = [...]`)."""
    i = h.find(var)
    if i < 0:
        return None
    j = h.find("[", i)
    depth, k = 0, j
    for k in range(j, len(h)):
        depth += h[k] == "["; depth -= h[k] == "]"
        if depth == 0:
            break
    try:
        return json.loads(h[j:k + 1])
    except Exception:
        return None


def rentcafe_inline(url, params):
    """RentCafe / Yardi sites embed every floor plan as JSON in the page: ysi.floorplansList (Beds, Baths, MinSqFt,
    MinRent, MaxRent, AvailableCount) and ysi.unitsList. Found 2026-11-17 on Willow Oaks through the Chrome extension.
    The page is often behind Cloudflare, so a copy the crawler already saved (params.html_file) is read first;
    a live fetch is the fallback. No browser, no LLM."""
    from listing_post import resolve_repo_file
    h = None
    for f in params.get("html_files") or []:
        f = resolve_repo_file(f)
        if os.path.exists(f):
            t = open(f, errors="replace").read()
            if "floorplansList" in t or "show-inclusive-fee-button" in t or 'id="fp-container-' in t or \
                    ("resource.rentcafe.com" in t and 'class="card-title' in t):
                h = t; break
    if h is None:
        h = HX.fetch(url)
    plans = _js_array(h, "floorplansList") or []
    if not plans:
        return rentcafe_fee_buttons(h) or rentcafe_cards(h)
    units = _js_array(h, "unitsList") or []
    names = {}
    # card markup: <div id="fp-container-867073"> ... <h2 class="property-title h4">Efficiency</h2>
    for m in re.finditer(r'id=["\']fp-container-(\d+)["\'][\s\S]{0,6000}?class=["\'][^"\']*property-title[^"\']*["\'][^>]*>\s*([^<]{1,60}?)\s*<', h, re.I):
        names.setdefault(m.group(1), m.group(2).strip())
    for u in units:                      # unitsList carries the plan name when the card markup differs
        if u.get("FloorplanId") and u.get("FloorplanName"):
            names.setdefault(str(u["FloorplanId"]), u["FloorplanName"])
    rows = []
    for f in plans:
        rmin = HX._num(f.get("MinRent")); rmax = HX._num(f.get("MaxRent"))
        n_av = f.get("AvailableCount")
        rows.append(HX._row(
            unit_or_floorplan_label=names.get(str(f.get("Id"))) or f.get("FloorplanName") or f"Floorplan {f.get('Id')}",
            beds=f.get("Beds", ""), baths=f.get("Baths", ""), sqft=f.get("MinSqFt") or "",
            base_rent=rmin if rmin and rmin >= HX.MIN_PLAUSIBLE_RENT else "", price_basis="base" if rmin else "",
            availability=" — ".join(x for x in [f"{n_av} available" if n_av is not None else "",
                                                 f"advertised range ${int(rmin)}-${int(rmax)}" if rmin and rmax and rmax > rmin else ""] if x),
            price_status="listed" if rmin and rmin >= HX.MIN_PLAUSIBLE_RENT else "not_publicly_listed"))
    return rows


HX.EXTRACTORS["rentcafe_inline"] = rentcafe_inline


def repli360_feed(url, params):
    """Repli360 / RRAC widget, read from its own server instead of a browser. The widget script
    app.repli360.com/admin/rrac-website-script/<token> carries `var site_id = 'NNNN'`; the cards come from
    POST app.repli360.com/admin/template-render. That host is not behind the property's bot protection
    (found 2026-11-17 in Chrome on Marq Uptown, whose own domain started blocking headless browsers).
    Same fields as the legacy browser parser (dom_extract.js repli360)."""
    import urllib.request, html as _h
    sid = params.get("site_id")
    if not sid:
        js = HX.fetch(params["script_url"])
        m = re.search(r"var site_id = '(\d+)'", js)
        sid = m.group(1) if m else None
    if not sid:
        return []
    body_q = f"site_id={sid}&action=&ready_script=dom_load&template_type=&source=&property_id=&zpopUp="
    req = urllib.request.Request("https://app.repli360.com/admin/template-render", data=body_q.encode(),
                                 headers={"User-Agent": HX.UA, "Referer": url,
                                          "Content-Type": "application/x-www-form-urlencoded"})
    page = urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "replace")
    card_rx = re.compile(r'<div[^>]*class="[^"]*\brracFloorplan\b([^"]*)"([^>]*)>([\s\S]*?)(?=<div[^>]*class="[^"]*\brracFloorplan\b|$)')
    rows, seen = [], set()
    for m in card_rx.finditer(page):
        cls, attrs, body = m.group(1), m.group(2), m.group(3)[:20000]

        def a(k):
            mm = re.search(k + r"""\s*=\s*["']([^"']*)["']""", attrs, re.I)
            return mm.group(1) if mm else ""
        h2 = re.search(r"<h2[^>]*>([\s\S]*?)</h2>", body)
        name = _h.unescape(re.sub(r"<[^>]+>|\s+", " ", h2.group(1)).strip()) if h2 else a("data-fpName")
        detail = re.search(r'class="decp"[\s\S]*?<p[^>]*>([\s\S]*?)</p>', body)
        detail = re.sub(r"<[^>]+>|\s+", " ", detail.group(1)).strip() if detail else ""
        price = re.search(r'class="rrac-price[^"]*"[^>]*>([\s\S]*?)</', body)
        price = HX._num(re.sub(r"<[^>]+>", "", price.group(1))) if price else ""
        call = "call-for-pricing" in body and price == ""
        pmin, pmax = HX._num(a("data-min-price")), HX._num(a("data-max-price"))
        rent = "" if call else (price if price != "" else pmin)
        baths = re.search(r"([\d.]+)\s*bath", detail, re.I)
        img = re.search(r'<img[^>]+(?:data-src|src)="([^"]+)"', body)
        key = (name, rent, a("data-size"))
        if not name or key in seen:
            continue
        seen.add(key)
        try:
            dates = ", ".join(json.loads(a("data-available-date") or "[]")[:3])
        except Exception:
            dates = a("data-available-date")
        rng = f"advertised range ${int(pmin)}-${int(pmax)}" if pmin != "" and pmax != "" and pmax > pmin else ""
        rows.append(HX._row(unit_or_floorplan_label=name, beds=a("data-bed"), baths=baths.group(1) if baths else "",
                            sqft=a("data-size"), base_rent=rent, price_basis="base" if rent != "" else "",
                            availability=" — ".join(x for x in ["Available" if "available" in cls else "Unavailable",
                                                                  f"move-in: {dates}" if dates else "", rng] if x),
                            layout_image_url=img.group(1) if img else "",
                            price_status="listed" if rent != "" else "not_publicly_listed"))
    return rows


HX.EXTRACTORS["repli360_feed"] = repli360_feed


# ---------------------------------------------------------------- ports from FML_scraper (2026-11-17)

def _street_key(addr):
    """'3628 S Hampton Ct. - 116, Bryan' -> (3628, 'hampton')"""
    m = re.match(r"\s*(\d+)\s+(?:[NSEW]\.?\s+|north\s+|south\s+|east\s+|west\s+)?([A-Za-z0-9]+)", addr or "", re.I)
    return (int(m.group(1)), m.group(2).lower()) if m else None


def appfolio_smart(url, params):
    """AppFolio public listings portal, matched to ONE building without hand config.

    FML_scraper matched with hand-typed address strings per building (Preservation Square: '901 w 22nd' + '904 w 21st')
    and, for some, the portal's own property filter (?filters[property_list]=Lone Star Lofts). A complex spans several
    street numbers (Richmond Ridge: roster 3620 S Hampton Ct, units at 3628/3629), so one address string misses.
    Order: (1) property filter by the building's names; (2) markers within params.radius_m (150) of the building's
    coordinates; (3) same street name and house number within +-80. Markers carry lat/lng, rent_range, unit_specs."""
    from common import haversine_m
    portal = params["portal"].rstrip("/")

    def markers(u):
        h = HX.fetch(u)
        mk = re.search(r"markers:\s*(\[[^\n]*\])", h)
        return json.loads(mk.group(1)) if mk else []
    allm = markers(portal + "/listings")
    picked, how = [], ""
    for n in params.get("names") or []:
        from urllib.parse import quote
        sub = markers(f"{portal}/listings?filters%5Bproperty_list%5D={quote(n)}")
        if sub and len(sub) < len(allm):
            picked, how = sub, f"property filter '{n}'"
            break
    if not picked and params.get("lat") is not None:
        picked = [m for m in allm if m.get("latitude") and
                  haversine_m(params["lat"], params["lng"], m["latitude"], m["longitude"]) <= params.get("radius_m", 150)]
        how = "within %d m of the building" % params.get("radius_m", 150)
    if not picked and params.get("street"):
        num, st = params["street"]
        picked = [m for m in allm if (k := _street_key(m.get("address"))) and k[1] == st and abs(k[0] - num) <= 80]
        how = f"same street, number within 80 of {num}"
    rows = []
    for m in picked:
        specs = m.get("unit_specs", "")
        bm = re.search(r"(\d+)\s*bd", specs); thm = re.search(r"(\d+(?:\.\d+)?)\s*ba", specs); sm = re.search(r"([\d,]+)\s*Sq", specs)
        rent = HX._num(m.get("rent_range"))
        rows.append(HX._row(unit_or_floorplan_label=f"{m.get('address', '').split(',')[0]} — {specs}",
                            beds=bm.group(1) if bm else ("0" if "Studio" in specs else ""), baths=thm.group(1) if thm else "",
                            sqft=sm.group(1).replace(",", "") if sm else "", base_rent=rent, price_basis="base" if rent else "",
                            availability=f"listed vacancy (matched by {how})",
                            price_status="listed" if rent else "not_publicly_listed"))
    return rows


HX.EXTRACTORS["appfolio_smart"] = appfolio_smart


def rentcafe_cards(h):
    """Newer RentCafe template (2026): no ysi.floorplansList and no fee buttons. Each plan is a server-rendered card
    <div id="fp-container-<id>"> with <h2 class="card-title">A1</h2>, 'N Bed', 'N Bath', 'NNN Sq. Ft.',
    'Starting at $725.00' (or 'Call for details'), and a plan image on resource.rentcafe.com.
    Found 2026-11-17 on Dwell at 1600 and 100 Park through Chrome; the same cards are in any saved copy of the page."""
    import html as _h
    rows = []
    parts = re.split(r'(?=<div[^>]+id="fp-container-\d+")', h)
    if len(parts) < 2:
        # 'featured floor plans' variant (Sundance & Sausalito): no fp-container wrapper; each plan starts at its
        # <h2 class="card-title"> and its beds/baths/sqft sit in separate <li> items
        parts = re.split(r'(?=<h2[^>]*class="[^"]*card-title)', h)
    for p in parts[1:]:
        p = p[:15000]
        t = _h.unescape(re.sub(r"<[^>]+>", " ", p)).replace("\xa0", " ")
        t = re.sub(r"\s+", " ", t)
        # the card ends at its own tour / waitlist buttons; a 'Call for details' card has no price of its own
        t = re.split(r"Schedule a Tour|Apply to Waitlist|Get Notified", t, flags=re.I)[0]
        if re.search(r"call for details|inquire for details", t, re.I) and not re.search(r"\$\s?\d", t.split("Call for details")[0]):
            t = re.sub(r"\$\s?[\d,.]+", "", t)
        nm = re.search(r'<h2[^>]*class="[^"]*card-title[^"]*"[^>]*>([\s\S]*?)</h2>', p)
        name = _h.unescape(re.sub(r"<[^>]+>|\s+", " ", nm.group(1))).strip() if nm else ""
        beds = re.search(r"(\d+|Studio)\s*Bed", t, re.I)
        baths = re.search(r"([\d.]+)\s*Bath", t, re.I)
        sqft = re.search(r"([\d,]{3,6})\s*Sq\.?\s*Ft", t, re.I)
        price = re.search(r"(?:Starting at|From)?\s*\$\s?([\d,]{3,6})(?:\.\d\d)?", t)
        img = re.search(r'<img[^>]+src="(https://resource\.rentcafe\.com/[^"]+)"', p)
        rent = HX._num(price.group(1)) if price else ""
        if rent != "" and rent < HX.MIN_PLAUSIBLE_RENT:
            rent = ""
        b = beds.group(1) if beds else ("0" if re.search(r"\bstudio\b", name + " " + t[:200], re.I) else "")
        rows.append(HX._row(unit_or_floorplan_label=name or "floor plan", beds="0" if b.lower() == "studio" else b,
                            baths=baths.group(1) if baths else "", sqft=sqft.group(1).replace(",", "") if sqft else "",
                            base_rent=rent, price_basis="base" if rent != "" else "",
                            availability="starting price on the card" if rent != "" else "card shows no price (call for details)",
                            layout_image_url=img.group(1) if img else "",
                            price_status="listed" if rent != "" else "not_publicly_listed"))
    return rows


def rentcafe_heading_rows(text):
    """RentCafe heading cards (The Lyric, 2026-12-18): the oculus data-floorplan-* anchors are gone.

    Collapsed text is ``One Bedroom A4 1 Bed 1 Bath 539 Sq. Ft. 4 Available ... Starting at $2,281.00``
    or ``Studio A1 Studio 1 Bath 475- to 491 Sq. Ft. ... Starting at $1,645.00`` or ``Call for details``.
    The first number of a sqft range is stored. A later copy of the same plan name is dropped.
    A missing price is not_publicly_listed. This does not run on a Cloudflare challenge page."""
    t = " ".join((text or "").split())
    if re.search(r"just a moment|performing security verification|cf-challenge", t[:500], re.I):
        return []
    rx = re.compile(
        r"(?P<name>Studio [A-Z]\d+|One Bedroom(?: Den)? [A-Z]\d+|Two Bedroom(?: -)? [A-Z0-9][\w \-+]*?|Townhome TH\d+(?: \+ Den)?)"
        r"\s+-?\s*(?P<beds>\d+|Studio)(?: Bed)?"
        r"\s+-?\s*(?P<baths>[\d.]+) Bath"
        r"\s+-?\s*(?P<sqft>[\d,]+)(?:- to [\d,]+)? Sq\. Ft\."
        r"(?: (?P<avail>\d+) Available)?"
        r"(?:(?!Starting at|Call for details).){0,700}?"
        r"(?:Starting at \$(?P<price>[\d,]+\.\d\d)|Call for details)")
    rows, seen = [], set()
    for m in rx.finditer(t):
        name = re.sub(r"\s+", " ", m.group("name")).strip(" -")
        if not name or name in seen:
            continue
        seen.add(name)
        beds = "0" if m.group("beds").lower() == "studio" else m.group("beds")
        price = HX._num(m.group("price")) if m.group("price") else ""
        if price != "" and price < HX.MIN_PLAUSIBLE_RENT:
            price = ""
        avail = []
        if m.group("avail"):
            avail.append(f"{m.group('avail')} available")
        if price == "":
            avail.append("card shows no price (call for details)")
        rows.append(HX._row(
            unit_or_floorplan_label=name, beds=beds, baths=m.group("baths"),
            sqft=m.group("sqft").replace(",", ""),
            base_rent=price, price_basis="base" if price != "" else "",
            availability="; ".join(avail),
            price_status="listed" if price != "" else "not_publicly_listed"))
    return rows


_FP_CONTAINER = re.compile(r'<div\b[^>]*\bid="fp-container-\d+"[^>]*>', re.I)
_DIV_TOKEN = re.compile(r"<div\b|</div>", re.I)


def _fp_container_blocks(h):
    """Each #fp-container-N element. Div depth closes the card so the last one does not swallow the footer."""
    blocks = []
    for start in _FP_CONTAINER.finditer(h or ""):
        depth = 0
        for tok in _DIV_TOKEN.finditer(h, start.start()):
            if tok.group(0).lower().startswith("<div"):
                depth += 1
            else:
                depth -= 1
                if depth == 0:
                    blocks.append(h[start.start():tok.end()])
                    break
    return blocks


def _saved_capture(params):
    """First existing params.html_files page. None when the pin lists no files.

    "" when it lists files and none are on disk: that is not a reason to open the
    live URL. The Lyric's host answers Cloudflare 403, and headless Chrome stays
    on Performing security verification."""
    from listing_post import resolve_repo_file
    files = (params or {}).get("html_files") or []
    if not files:
        return None
    for f in files:
        path = resolve_repo_file(f)
        if os.path.exists(path):
            return open(path, errors="replace").read()
    return ""


def rentcafe_shown_cards(url, params):
    """RentCafe floor-plan cards from a box Chrome capture (The Lyric, 2026-12-18).

    The rent is the visible bold line (`Starting at $1,650.00`). A card that says
    `Call for details` stays unpriced: `setGA4Cookie(...)` and `data-floorplan-price`
    on that card are not the public rent. Sqft `475- to 491` keeps 475. When
    params.html_files is set, the live URL is not requested, including when the
    path is missing.
    """
    import html as _h
    page = _saved_capture(params)
    if not page:
        return []
    title = re.search(r"<title>([^<]*)", page, re.I)
    head = ((title.group(1) if title else "") + " " + page[:1500])
    if re.search(r"just a moment|performing security verification|cf-challenge|attention required", head, re.I):
        return []
    rows = []
    for block in _fp_container_blocks(page):
        nm = re.search(r'<h2[^>]*class="[^"]*card-title[^"]*"[^>]*>([\s\S]*?)</h2>', block, re.I)
        if not nm:
            continue
        name = re.sub(r"\s+", " ", _h.unescape(re.sub(r"<[^>]+>", " ", nm.group(1)))).strip()
        if not name:
            continue
        bed = re.search(r'class="[^"]*\bnu-bed\b[^"]*"[^>]*>\s*</span>\s*(?:(\d+)|Studio)\b', block, re.I)
        baths = re.search(r'class="[^"]*\bnu-bathroom\b[^"]*"[^>]*>\s*</span>\s*([\d.]+)', block, re.I)
        sq = re.search(
            r'class="[^"]*\bnu-area\b[^"]*"[^>]*>\s*</span>\s*([\d,]+)'
            r'(?:\s*-\s*(?:<span[^>]*>\s*to\s*</span>\s*)?[\d,]+)?\s*Sq',
            block, re.I)
        shown = re.search(r'class="font-weight-bold\s+mb-1 text-md"[^>]*>\s*([^<]+)', block, re.I)
        shown_txt = (shown.group(1) if shown else "").strip()
        price = HX._num(shown_txt) if "$" in shown_txt else ""
        if price != "" and price < HX.MIN_PLAUSIBLE_RENT:
            price = ""
        avail_n = re.search(r'class="fp-availability"[^>]*>\s*(\d+)\s*Available', block, re.I)
        if price == "":
            availability = "card shows no price (call for details)"
        elif avail_n:
            availability = f"{avail_n.group(1)} available"
        else:
            availability = "starting price on the card"
        img = re.search(r'<img[^>]+src="(https://resource\.rentcafe\.com/[^"]+)"', block, re.I)
        if bed and bed.group(1):
            beds = bed.group(1)
        elif bed or re.search(r"\bstudio\b", name, re.I):
            beds = "0"
        else:
            beds = ""
        rows.append(HX._row(
            unit_or_floorplan_label=name, beds=beds, baths=baths.group(1) if baths else "",
            sqft=sq.group(1).replace(",", "") if sq else "",
            base_rent=price, price_basis="base" if price != "" else "",
            availability=availability, layout_image_url=img.group(1) if img else "",
            price_status="listed" if price != "" else "not_publicly_listed"))
    return rows


HX.EXTRACTORS["rentcafe_shown_cards"] = rentcafe_shown_cards


def rentcafe_fee_buttons(h):
    """FML_scraper rentcafe_ysi fallback: sites without ysi.floorplansList put base / mandatory fee / total on each
    card's fee-breakdown button (a.show-inclusive-fee-button data-fp_base_charge / _inclusive_charge / _total_charge).
    Static HTML attributes, so no browser is needed once the page is in hand."""
    rows = []
    for m in re.finditer(r"<a[^>]*show-inclusive-fee-button[^>]*>", h, re.I):
        tag = m.group(0)
        g = lambda k: (re.search(k + r"""=["']([^"']*)["']""", tag) or [None, ""])[1]
        aria = g("aria-label")
        name = (re.search(r"for floor plan\s+(.+?),", aria, re.I) or re.search(r"floor plan\s+(\S+)", aria, re.I) or [None, ""])[1]
        onclick = g("onclick")
        beds = (re.search(r"'floorplan_size':'(\d+)", onclick) or [None, ""])[1]
        sqft = (re.search(r"'square_footage':'([\d,]+)'", onclick) or [None, ""])[1].replace(",", "")
        base, total = HX._num(g("data-fp_base_charge")), HX._num(g("data-fp_total_charge"))
        rows.append(HX._row(unit_or_floorplan_label=name or "floor plan", beds=beds, sqft=sqft, base_rent=base,
                            total_price_with_mandatory_fees=total if total != base else "",
                            price_basis="base" if base != "" else "",
                            availability=f"mandatory fees ${g('data-fp_inclusive_charge')}" if g("data-fp_inclusive_charge") else "",
                            price_status="listed" if base != "" else "not_publicly_listed"))
    return rows


def advertised_range(url, params):
    """FML_scraper fallback_range, automated: a page that prices nothing per plan but states a property-wide range
    ('Rates starting at $1,085', '$899 - $1,250') becomes ONE row labelled as a range. Only used when every other
    extractor returned no priced rows, and only for text on the building's own pages."""
    t = ""
    for f in params.get("html_files") or []:
        if os.path.exists(f):
            from webtext import to_text
            t += "\n" + to_text(open(f, errors="replace").read(), limit=200000)
    m = re.search(r"(?:starting at|starting from|rates? (?:as low as|from|starting at)|from only|as low as)\s*\$\s?([\d,]{3,6})(?:\*|\.00)?"
                  r"(?:\s*(?:-|–|to)\s*\$\s?([\d,]{3,6}))?", t, re.I)
    if not m:
        return []
    lo = HX._num(m.group(1)); hi = HX._num(m.group(2)) if m.group(2) else ""
    if not lo or lo < HX.MIN_PLAUSIBLE_RENT:
        return []
    return [HX._row(unit_or_floorplan_label="property-wide advertised range", base_rent=lo, price_basis="base",
                    availability=f"page states '{m.group(0).strip()}'" + (f" (up to ${int(hi)})" if hi else ""),
                    price_status="listed")]


HX.EXTRACTORS["advertised_range"] = advertised_range


def university_rates(url, params):
    """University housing rate page (TAMU reslife.tamu.edu/rates/, UT housing.utexas.edu rate tables): one page lists
    every hall/apartment, each under a heading '<Name> ... Rates' followed by one or more tables.
    FML_scraper's ut_rates_table used a hand-set row filter per building; here the section is found by the building's
    own name in a heading. Each table's header says the period ('Monthly Rate' vs 'Fall or Spring Semester') and the
    text above it says whether it is per person/bedroom or per whole apartment - both are kept on the row
    (rate_period, and 'per person'/'by apartment' in the label) and nothing is converted."""
    import html as _h
    h = None
    for f in params.get("html_files") or []:
        if os.path.exists(f):
            h = open(f, errors="replace").read(); break
    h = h or HX.fetch(url)
    txt = lambda x: _h.unescape(re.sub(r"<[^>]+>|\s+", " ", x)).strip()
    want = [w.lower() for w in params.get("section_names") or []]
    heads = list(re.finditer(r"<h[1-6][^>]*>([\s\S]*?)</h[1-6]>", h, re.I))
    start = end = None
    for i, m in enumerate(heads):
        t = txt(m.group(1)).lower()
        if start is None and "rate" in t and any(w in t for w in want):
            start = m.end()
            nxt = [x for x in heads[i + 1:] if "rate" in txt(x.group(1)).lower()]
            end = nxt[0].start() if nxt else len(h)
    if start is None:
        return []
    sec = h[start:end]
    rows = []
    for tm in re.finditer(r"<table[\s\S]*?</table>", sec, re.I):
        before = txt(sec[max(0, tm.start() - 400):tm.start()]).lower()
        basis = "per person" if re.search(r"per person|per bedroom|per bed", before) else ("whole apartment" if "total apartment" in before or "by apt" in before else "")
        trs = re.findall(r"<tr[\s\S]*?</tr>", tm.group(0), re.I)
        if not trs:
            continue
        head = [txt(c) for c in re.findall(r"<t[hd][^>]*>([\s\S]*?)</t[hd]>", trs[0], re.I)]
        for tr in trs[1:]:
            cells = [txt(c) for c in re.findall(r"<t[hd][^>]*>([\s\S]*?)</t[hd]>", tr, re.I)]
            if len(cells) < 2:
                continue
            for j, c in enumerate(cells[1:], 1):
                amt = HX._num(c) if "$" in c else ""
                if amt == "":
                    continue
                col = head[j] if j < len(head) else ""
                period = "month" if re.search(r"month", col, re.I) else ("semester" if re.search(r"semester", col, re.I) else "")
                tier = re.sub(r"(?i)monthly rate|rate|fall or spring semester\*?", "", col).strip()
                bb = re.search(r"(one|two|three|four|five|\d)\s*br?\b", cells[0], re.I)
                words = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
                beds = (words.get(bb.group(1).lower()) or bb.group(1)) if bb else ""
                ba = re.search(r"(one|two|three|four|\d)\s*bath", cells[0], re.I)
                rows.append(HX._row(unit_or_floorplan_label=" ".join(x for x in [cells[0], tier and f"({tier})", basis and f"[{basis}]",
                                                                                  period and f"[per {period}]"] if x),
                                    beds=beds, baths=(words.get(ba.group(1).lower()) or ba.group(1)) if ba else "",
                                    base_rent=amt if period == "month" else "",
                                    price_basis="base" if period == "month" else "",
                                    availability=f"university rate: ${int(amt)} per {period or 'period'}" + (f", {basis}" if basis else ""),
                                    price_status="listed" if period == "month" else "not_publicly_listed"))
    return rows


HX.EXTRACTORS["university_rates"] = university_rates


def jsonld_offers(url, params):
    """schema.org structured data: many leasing sites publish each floor plan as a JSON-LD Offer
    (itemOffered.numberOfBedrooms / numberOfBathroomsTotal / accommodationFloorPlan.floorSize + image, price,
    availabilityStarts). Found 2026-11-17 on the apts247 vendor sites (The Ivy, The Grand 1501, Regency Gardens) and
    on ResMan, AppFolio-marketing and other A&M sites - 12 buildings across both campuses. Vendor-neutral: it is the
    data search engines read, so it is usually present even when the visible cards are drawn by a widget."""
    out, seen = [], set()
    pages = []
    for f in params.get("html_files") or []:
        if os.path.exists(f):
            pages.append(open(f, errors="replace").read())
    if not pages:
        pages = [HX.fetch(url)]

    def walk(x, acc):
        if isinstance(x, dict):
            if x.get("@type") == "Offer" and isinstance(x.get("itemOffered"), dict):
                acc.append(x)
            for v in x.values():
                walk(v, acc)
        elif isinstance(x, list):
            for v in x:
                walk(v, acc)
    for h in pages:
        for m in re.finditer(r"<script[^>]*application/ld\+json[^>]*>([\s\S]*?)</script>", h, re.I):
            try:
                d = json.loads(m.group(1))
            except Exception:
                continue
            offers = []
            walk(d, offers)
            for o in offers:
                it = o["itemOffered"]
                fp = it.get("accommodationFloorPlan") or {}
                name = it.get("name") or fp.get("name") or ""
                size = (fp.get("floorSize") or it.get("floorSize") or {})
                size = size.get("value") if isinstance(size, dict) else size
                price = HX._num(o.get("price") if o.get("price") is not None else (o.get("priceSpecification") or {}).get("price"))
                key = (name, price, size)
                if not name or key in seen:
                    continue
                seen.add(key)
                img = fp.get("image") or it.get("image") or ""
                img = img[0] if isinstance(img, list) and img else (img.get("url") if isinstance(img, dict) else img)
                ok = price != "" and price >= HX.MIN_PLAUSIBLE_RENT
                out.append(HX._row(
                    unit_or_floorplan_label=name, beds=it.get("numberOfBedrooms", ""),
                    baths=it.get("numberOfBathroomsTotal", it.get("numberOfFullBathrooms", "")),
                    sqft=int(size) if isinstance(size, (int, float)) else (size or ""),
                    base_rent=price if ok else "", price_basis="base" if ok else "",
                    availability=" — ".join(x for x in [(o.get("availability") or "").rsplit("/", 1)[-1],
                                                         f"available {o['availabilityStarts']}" if o.get("availabilityStarts") else "",
                                                         o.get("description") or ""] if x),
                    layout_image_url=img or "", price_status="listed" if ok else "not_publicly_listed"))
    return out


HX.EXTRACTORS["jsonld_offers"] = jsonld_offers


def _saved_or_live(url, params):
    out = [open(f, errors="replace").read() for f in params.get("html_files") or [] if os.path.exists(f)]
    return out or [HX.fetch(url)]


def jsonld_floorplans(url, params):
    """schema.org FloorPlan blocks (Rank Math 'FloorPlan' schema). Found 2026-11-24 on Brazos Oaks, whose cards are
    drawn by script but whose page head lists every plan: isPlanForApartment 'A2', floorSize 710, numberOfBedrooms,
    numberOfBathroomsTotal, layoutImage. No prices in this block (they come from another adapter or stay unpriced)."""
    out, seen = [], set()

    def walk(x, acc):
        if isinstance(x, dict):
            t = x.get("@type"); t = t if isinstance(t, list) else [t]
            if "FloorPlan" in t:
                acc.append(x)
            for v in x.values():
                walk(v, acc)
        elif isinstance(x, list):
            for v in x:
                walk(v, acc)
    for h in _saved_or_live(url, params):
        for m in re.finditer(r"<script[^>]*application/ld\+json[^>]*>([\s\S]*?)</script>", h, re.I):
            try:
                d = json.loads(m.group(1))
            except Exception:
                continue
            acc = []
            walk(d, acc)
            for f in acc:
                name = f.get("name") or f.get("isPlanForApartment") or ""
                name = name.get("name", "") if isinstance(name, dict) else name
                if not name or name in seen:
                    continue
                seen.add(name)
                size = f.get("floorSize"); size = size.get("value") if isinstance(size, dict) else size
                img = f.get("layoutImage") or f.get("image") or ""
                img = img[0] if isinstance(img, list) and img else (img.get("url") or img.get("contentUrl") or "" if isinstance(img, dict) else img)
                out.append(HX._row(unit_or_floorplan_label=name, beds=f.get("numberOfBedrooms", ""),
                                   baths=f.get("numberOfBathroomsTotal", f.get("numberOfFullBathrooms", "")),
                                   sqft=HX._num(size) if size else "", layout_image_url=img,
                                   availability="plan listed in the page's FloorPlan schema (no price there)",
                                   price_status="not_publicly_listed"))
    return out


HX.EXTRACTORS["jsonld_floorplans"] = jsonld_floorplans


def union_crm_fp(url, params):
    """Union CRM ('gounion') sites, e.g. every Mark-Taylor community page (ASU 2026-12-14). The floor-plans page is
    an empty React shell; the browser GETs https://my.gounion.com/api/v1/corporate/property/<id>/floor_plans/ with
    an X-Domain header naming the site (mark-taylor.com). No login, plain JSON: one object per plan with min_rent,
    available (units free now), bedrooms, bathrooms, square_footage, images. params: property_id (the "property"
    number beside "seo_url" in the page data), x_domain (default mark-taylor.com). Only configs that name this
    extractor use it; detection does not pick it."""
    import urllib.request
    pid = params["property_id"]
    req = urllib.request.Request(f"https://my.gounion.com/api/v1/corporate/property/{pid}/floor_plans/", headers={
        "User-Agent": HX.UA, "Accept": "application/json", "X-Domain": params.get("x_domain") or "mark-taylor.com",
        "Referer": url})
    with urllib.request.urlopen(req, timeout=45) as r:
        plans = json.loads(r.read().decode("utf-8", errors="replace"))
    out = []
    for p in plans if isinstance(plans, list) else []:
        units = [u for u in p.get("units") or [] if isinstance(u, dict)]
        hidden = any((u.get("owning_property") or {}).get("hide_pricing_on_sites") not in (None, "NO_HIDING") for u in units[:1])
        avail = int(p.get("available") or 0)
        price = HX._num(p.get("min_rent")) if (p.get("min_rent") and avail > 0 and not hidden) else ""
        beds = p.get("bedrooms"); baths = p.get("bathrooms")
        img = (p.get("images") or [""])[0]
        out.append(HX._row(unit_or_floorplan_label=p.get("display_name") or p.get("plan") or "",
                           beds="" if beds is None else str(int(beds)), baths="" if baths is None else f"{baths:g}",
                           sqft=str(p.get("square_footage") or ""), base_rent=price,
                           price_basis="base" if price != "" else "",
                           availability=(f"{avail} available, starting at" if avail > 0 else "no units available now"),
                           layout_image_url=img,
                           price_status="listed" if price != "" else "not_publicly_listed"))
    return out


HX.EXTRACTORS["union_crm_fp"] = union_crm_fp


def _airo_plans_from_js(js, page_url):
    """Airo app-builder shells (Apache Rock, 2026-12-18) ship the plan list inside the hashed /assets/index-*.js
    the empty HTML points at. plans:[{name, tagline, price, lease, floorPlanImage}]. No browser."""
    from urllib.parse import urljoin
    i = (js or "").find("plans:[")
    if i < 0:
        return []
    chunk = js[i:i + 30000]
    rows, seen = [], set()
    for part in re.split(r'(?=\{id:"plan-)', chunk)[1:]:
        name = re.search(r'name:"([^"]*)"', part)
        tag = re.search(r'tagline:"([^"]*)"', part)
        price = re.search(r'price:"\$?([\d,]+)"', part)
        lease = re.search(r'lease:"([^"]*)"', part)
        badge = re.search(r'badge:"([^"]*)"', part)
        img = re.search(r'floorPlanImage:"([^"]+)"', part)
        if not name or not price:
            continue
        amt = HX._num(price.group(1))
        if amt == "" or amt < HX.MIN_PLAUSIBLE_RENT:
            continue
        label = (tag.group(1).split("|")[0].strip() if tag else "") or name.group(1)
        if label in seen:
            continue
        seen.add(label)
        beds = re.search(r"(\d+)\s*-\s*bed", name.group(1), re.I)
        baths = re.search(r"(\d+(?:\.\d+)?)\s*-\s*bath", name.group(1), re.I)
        note = "; ".join(x for x in [lease.group(1) if lease else "", (badge.group(1).lower() if badge else "")] if x)
        src = img.group(1) if img else ""
        rows.append(HX._row(unit_or_floorplan_label=label, beds=beds.group(1) if beds else "",
                           baths=baths.group(1) if baths else "", base_rent=amt, price_basis="base",
                           availability=note or "price as printed on the floor-plans page",
                           layout_image_url=urljoin(page_url, src) if src else "",
                           price_status="listed"))
    return rows


def _airo_bundle_rows(url, html):
    """None when this is not an Airo shell. Otherwise the plans from the module the shell names."""
    if not html or "airo" not in html:
        return None
    m = re.search(r'<script[^>]+type="module"[^>]+src="(/assets/index-[^"]+\.js)"', html)
    if not m:
        return None
    from urllib.parse import urljoin
    return _airo_plans_from_js(HX.fetch(urljoin(url, m.group(1))), url)


def hyphen_plan_lines(url, params):
    """Small static sites that print each plan as a heading line '<Spacious> 1-Bedroom, 1-Bath | ...' followed within
    three lines by '$1,455 / month' (Apache Rock Apartments, ASU 2026-12-14). text_plan_live misses the hyphenated
    '1-Bedroom' form. An Airo rebuild of that page is an empty shell; the same plans live in its JS bundle
    (2026-12-18). Opt-in by config only; detection does not pick it."""
    from webtext import to_text
    h = HX.fetch(url) or ""
    bundled = _airo_bundle_rows(url, h)
    if bundled is not None:
        return bundled
    if params.get("render") or len(h) < 5000:          # script shell: read the rendered page
        h = _rendered(url)
    lines = [l.strip() for l in to_text(h).split("\n") if l.strip()]
    out, seen = [], set()
    for i, l in enumerate(lines):
        m = re.search(r"\b(studio|\d)[-\s]bed(?:room)?s?\b[,/|\s]*(?:(\d(?:\.\d)?)[-\s]bath(?:room)?s?)?", l, re.I)
        if not m or len(l) > 120:
            continue
        price = ""
        for nxt in lines[i + 1:i + 4]:
            pm = re.match(r"^\$\s?([\d,]{3,6})(?:\.\d\d)?\s*(?:/\s*(?:month|mo))?", nxt, re.I)
            if pm:
                price = HX._num(pm.group(1)); break
        if price == "" or price < HX.MIN_PLAUSIBLE_RENT:
            continue
        label = l.split("|")[0].strip()
        if label in seen:
            continue
        seen.add(label)
        beds = "0" if m.group(1).lower() == "studio" else m.group(1)
        out.append(HX._row(unit_or_floorplan_label=label, beds=beds, baths=m.group(2) or "", base_rent=price,
                           price_basis="base", availability="price as printed on the floor-plans page",
                           price_status="listed"))
    return out


HX.EXTRACTORS["hyphen_plan_lines"] = hyphen_plan_lines


def field_plan_cards(url, params):
    """Plan cards that print labelled fields one per line (ASU 2026-12-14): the marketapts.com template
    (Willow Creek, Emerson Park, Emerson Square: 'STDO-405 / Sq Feet: 405 / Bedrooms: 1 / Bathrooms: 0 / Deposit: /
    $200.00 / $ 1079.00 / per month / Starting at') and manager pages like kaykayrealty.com ('Bed(s): 1 / Bath(s): 1 /
    SqFt: 658-663 / Rent: $1051 - $1262 / Deposit: ...'). Deposit amounts are skipped. Plain HTTP, rendered page when
    the fields are drawn by script. Opt-in by config only; detection does not pick it."""
    from webtext import to_text
    def lines_of(h):
        return [l.strip() for l in to_text(h or "").split("\n") if l.strip()]
    BED = re.compile(r"^(?:Bedrooms|Bed\(s\)|Beds)\s*:\s*(studio|\d+)", re.I)
    lines = lines_of(HX.fetch(url))
    if not any(BED.match(l) for l in lines):
        lines = lines_of(_rendered(url))
    out, seen = [], set()
    for i, l in enumerate(lines):
        m = BED.match(l)
        if not m:
            continue
        beds = "0" if m.group(1).lower() == "studio" else m.group(1)
        win = lines[i + 1:i + 10]
        baths = sqft = price = hi = ""
        for j, w in enumerate(win):
            if BED.match(w):
                break
            if (b := re.match(r"^Bath(?:room)?s?(?:\(s\))?\s*:\s*([\d.]+)", w, re.I)) and baths == "":
                baths = b.group(1)
            if (q := re.match(r"^(?:Sq\.?\s*F(?:ee)?t|SqFt)\s*:\s*([\d,]+)", w, re.I)) and sqft == "":
                sqft = q.group(1).replace(",", "")
            if (r := re.match(r"^Rent\s*:\s*\$\s?([\d,]+(?:\.\d\d)?)(?:\s*-\s*\$\s?([\d,]+(?:\.\d\d)?))?", w, re.I)) and price == "":
                price = HX._num(r.group(1)); hi = HX._num(r.group(2)) if r.group(2) else ""
            pm = re.match(r"^\$\s?([\d,]+(?:\.\d\d)?)$", w)
            if pm and price == "" and not (j and re.match(r"^Deposit", win[j - 1], re.I)) and \
                    j + 1 < len(win) and re.search(r"per month|/\s*mo", win[j + 1], re.I):
                price = HX._num(pm.group(1))
        name = ""
        back = lines[max(0, i - 3):i]
        for k in range(len(back) - 1, -1, -1):
            if re.match(r"^(?:Sq\.?\s*F|SqFt|Bath|Deposit|Rent|Bed|\$|\[|\(img|per month|Starting)", back[k], re.I):
                continue
            if len(back[k]) <= 40:
                name = back[k]
            break
        if not sqft:
            q = next((re.match(r"^(?:Sq\.?\s*F(?:ee)?t|SqFt)\s*:\s*([\d,]+)", b, re.I) for b in back if re.match(r"^(?:Sq\.?\s*F(?:ee)?t|SqFt)\s*:", b, re.I)), None)
            sqft = q.group(1).replace(",", "") if q else ""
        label = name or f"{beds} bed / {baths or '?'} bath"
        if price != "" and price < HX.MIN_PLAUSIBLE_RENT:
            price = ""
        key = (label, beds, baths, sqft, price)
        if key in seen:
            continue
        seen.add(key)
        out.append(HX._row(unit_or_floorplan_label=label, beds=beds, baths=baths, sqft=sqft, base_rent=price,
                           price_basis="base" if price != "" else "",
                           availability=(f"advertised range ${int(price)}-${int(hi)}" if price != "" and hi else
                                         ("starting at" if price != "" else "plan listed with no price")),
                           price_status="listed" if price != "" else "not_publicly_listed"))
    return out if len(out) <= 60 else []


HX.EXTRACTORS["field_plan_cards"] = field_plan_cards


def stacked_plan_lines(url, params):
    """Site-builder plan cards that stack each fact on its own line (ASU 2026-12-14): '2 Bed / | / 2 Bath / | /
    950 Sq. Ft. / $500 / Starting at / $1,299' (1133 West Fifth) or label-then-value 'Price / $1100 & up / Sq Ft / 642 /
    Beds / 1 / Baths / 1' (Tempe Cottages). A price right after 'Starting at' or 'Price' wins; a bare $ line counts only
    when no such label is in the card. Plain HTTP, rendered page as fallback. Opt-in by config only."""
    from webtext import to_text
    def lines_of(h):
        return [l.strip() for l in to_text(h or "").split("\n") if l.strip() and l.strip() not in ("|", "·")]
    BED = re.compile(r"^(?:(studio)|(\d)\s*(?:bed(?:room)?s?|br))$", re.I)
    def is_bed(ls, i):
        if (bm := BED.match(ls[i])):
            return bm.group(1) or bm.group(2)
        if ls[i].lower() == "beds" and i + 1 < len(ls) and re.fullmatch(r"\d", ls[i + 1]):
            return ls[i + 1]
        return None
    def parse(ls):
        return _stacked_parse(ls, is_bed, BED, bool(params.get("price_before")))
    def priced(rows):
        return sum(1 for r in rows if r["base_rent"] != "")
    rows = parse(lines_of(HX.fetch(url)))
    if params.get("render") or not priced(rows):     # prices filled by script ('Starting at $-->'): rendered page
        r2 = parse(lines_of(_rendered(url)))
        if (priced(r2), len(r2)) > (priced(rows), len(rows)):
            rows = r2
    if priced(rows):           # an unpriced copy of a priced card (desktop + mobile) is noise
        rows = [r for r in rows if r["base_rent"] != "" or not any(
            o["base_rent"] != "" and ((o["beds"], o["sqft"]) == (r["beds"], r["sqft"]) or
                                      o["unit_or_floorplan_label"] == r["unit_or_floorplan_label"]) for o in rows)]
    return rows if len(rows) <= 60 else []


def _stacked_parse(lines, is_bed, BED, price_before=False):
    out, seen = [], {}
    def bath_near(i):
        return any(re.match(r"^(\d(?:\.\d)?\s*(?:bath|ba\b)|baths?$)", w, re.I) for w in lines[i + 1:i + 3])
    beds_at = [i for i in range(len(lines)) if is_bed(lines, i) is not None and bath_near(i)
               and not (i and is_bed(lines, i - 1) is not None)]      # 'Studio / Studio / 1.0 BA': one card
    for n, i in enumerate(beds_at):
        b = is_bed(lines, i)
        lo = max(0, i - 8, (beds_at[n - 1] + 2) if n else 0)
        hi = min(len(lines), i + 9, beds_at[n + 1] if n + 1 < len(beds_at) else len(lines))
        win = lines[lo:hi]
        price = ""
        if price_before:         # params.price_before: '[Starting at $1,040 / Rillito / 1 bed / 1 bath' (505 West)
            for w in reversed(lines[lo:i]):
                if (sm := re.match(r"^\[?(?:starting at|from)\s*\$\s?([\d,]{3,6})", w, re.I)):
                    price = HX._num(sm.group(1)); break
        for j, w in enumerate([] if price_before else win):
            if (sm := re.match(r"^(?:starting at|from)\s*\$\s?([\d,]{3,6})", w, re.I)) and j > i - lo:
                price = HX._num(sm.group(1)); break
            if re.match(r"^(starting at|price)$", w, re.I) and j + 1 < len(win):
                pm = re.match(r"^\$\s?([\d,]{3,6})", win[j + 1])
                if pm:
                    price = HX._num(pm.group(1)); break
        if price == "" and not price_before:          # no 'Starting at' / 'Price' label: a '$1,199 / mo' line after the bed line
            for w in lines[i + 1:hi]:
                if (pm := re.match(r"^\$\s?([\d,]{3,6})\s*/\s*(?:mo|month)\b", w, re.I)):
                    price = HX._num(pm.group(1)); break
        baths = sqft = ""
        for j, w in enumerate(win):
            if (m := re.match(r"^(\d(?:\.\d)?)\s*(?:bath|ba\b)", w, re.I)) and not baths:
                baths = m.group(1)
            if w.lower() == "baths" and j + 1 < len(win) and re.fullmatch(r"\d(?:\.\d)?", win[j + 1]) and not baths:
                baths = win[j + 1]
            if (m := re.match(r"^([\d,]{3,5})\s*sq\.?\s*ft", w, re.I)) and not sqft:
                sqft = m.group(1).replace(",", "")
            if w.lower() in ("sq ft", "sq. ft.", "sqft") and j + 1 < len(win) and re.fullmatch(r"[\d,]{3,5}", win[j + 1]) and not sqft:
                sqft = win[j + 1].replace(",", "")
        name = next((w for w in reversed(lines[max(0, i - 3):i]) if re.fullmatch(r"[A-Z]{1,3}\d{0,2}[A-Z]?|Floorplan \w+", w)), "") or \
            next((w for w in reversed(lines[max(0, i - 2):i]) if not BED.match(w) and len(w) <= 30 and re.search(r"[A-Za-z]\d|\d[A-Za-z]", w)
                  and not w.startswith(("[", "(", "$"))), "")
        if price_before and not name and i and len(lines[i - 1]) <= 40 and not re.match(r"^[\[($]", lines[i - 1]):
            name = lines[i - 1]
        if price != "" and price < HX.MIN_PLAUSIBLE_RENT:
            price = ""
        bd = "0" if b.lower() == "studio" else b
        label = name or f"{bd} bed / {baths or '?'} bath"
        key = (bd, baths, sqft, price)
        if key in seen:              # the same card printed twice (desktop + mobile): keep the named copy
            if name and not re.search(r"bed / ", out[seen[key]]["unit_or_floorplan_label"]) is None:
                out[seen[key]]["unit_or_floorplan_label"] = label
            continue
        seen[key] = len(out)
        out.append(HX._row(unit_or_floorplan_label=label, beds=bd, baths=baths, sqft=sqft, base_rent=price,
                           price_basis="base" if price != "" else "",
                           availability="starting at" if price != "" else "plan listed with no price",
                           price_status="listed" if price != "" else "not_publicly_listed"))
    return out


HX.EXTRACTORS["stacked_plan_lines"] = stacked_plan_lines


def entrata_unit_cards(url, params):
    """Entrata's 2026 property-site theme, read from the rendered page (ASU 2026-12-14: Modera Rio Salado, The Warhol,
    The Madery, Solaire on Scottsdale). Unit cards print '# / 2021 / 1 Bed, 1 Bath / 638 SqFt / A02 / Rent at $1,750';
    plan cards print 'Manhattan Special / 2 Bed, 1 Bath, 837 SqFt 4 Available / Starting from $1,299/month'.
    entrata_pp reads these pages' names but not their prices. Opt-in by config only; detection does not pick it."""
    from webtext import to_text
    raw = [l.strip() for l in to_text(_rendered(url)).split("\n") if l.strip()]
    lines = []
    for l in raw:            # third layout (The Warhol, The Madery): 'S1P / Studio / / 1 Bath / — / 600 sq. ft / $927 – $1,030/month'
        if lines and l.startswith("/ ") and re.fullmatch(r"(?:studio|\d+\s*Bed)", lines[-1], re.I):
            lines[-1] = lines[-1] + " " + l
        else:
            lines.append(l)
    BB = re.compile(r"^(studio|\d+)\s*(?:Bed)?\s*[,/]\s*([\d.]+)\s*Bath(?:,\s*([\d,]+)\s*SqFt)?", re.I)
    PR = re.compile(r"(?:Rent at|Starting from|Starting at|From)?\s*\$\s?([\d,]{3,6})(?:\s*/\s*month)?", re.I)
    out, seen = [], set()
    for i, l in enumerate(lines):
        m = BB.match(l)
        if not m:
            continue
        beds = "0" if m.group(1).lower() == "studio" else m.group(1)
        sqft = (m.group(3) or "").replace(",", "")
        unit = lines[i - 1] if i and re.fullmatch(r"[A-Z]?\d{2,5}[A-Z]?", lines[i - 1]) and i > 1 and lines[i - 2] == "#" else ""
        nxt = lines[i + 1:i + 6]
        plan = ""
        if not sqft:
            q = next((re.match(r"^([\d,]{3,5})\s*sq\.?\s*ft", w, re.I) for w in nxt[:3] if re.match(r"^[\d,]{3,5}\s*sq\.?\s*ft", w, re.I)), None)
            sqft = q.group(1).replace(",", "") if q else ""
        if unit:
            if nxt and (q := re.match(r"^([\d,]{3,5})\s*SqFt$", nxt[0], re.I)):
                sqft = q.group(1).replace(",", ""); plan = nxt[1] if len(nxt) > 1 else ""
        else:
            plan = lines[i - 1] if i and len(lines[i - 1]) <= 60 and not lines[i - 1].startswith(("[", "(img")) else ""
        price = ""
        for w in nxt:
            if BB.match(w) or w == "#":
                break
            pm = PR.search(w) if re.search(r"\$", w) and not re.search(r"deposit|fee|app", w, re.I) else None
            if pm:
                price = HX._num(pm.group(1)); break
        if price != "" and price < HX.MIN_PLAUSIBLE_RENT:
            price = ""
        label = f"{plan} — {unit}" if unit and plan else (plan or unit or f"{beds} bed / {m.group(2)} bath")
        key = (label, price)
        if key in seen:
            continue
        seen.add(key)
        out.append(HX._row(unit_or_floorplan_label=label, beds=beds, baths=m.group(2), sqft=sqft, base_rent=price,
                           price_basis="base" if price != "" else "",
                           availability=("available unit" if unit else "starting at") if price != "" else "no price shown (none available)",
                           price_status="listed" if price != "" else "not_publicly_listed"))
    return out


HX.EXTRACTORS["entrata_unit_cards"] = entrata_unit_cards


def elementor_fp_posts(url, params):
    """WordPress + Elementor 'Posts' widget over a floor_plans post type: <article class="... type-floor_plans">
    with a thumbnail <img>, <h3 class="elementor-post__title"> and an excerpt '1 bed | 1 bath | 408sqft'.
    One manager's College Station template (liveat<name>collegestation.com: Parkway Circle, Arbor Square, College Main,
    The Gables, Redstone, Scandia, Villa West, Walden Pond - 8 buildings). Prices are not on these cards."""
    import plan_images as PI
    import lxml.html
    out, seen = [], set()
    for h in _saved_or_live(url, params):
        root = lxml.html.fromstring(h)
        for art in root.xpath("//article[contains(concat(' ', normalize-space(@class), ' '), ' type-floor_plans ')]"):
            t = art.xpath(".//*[contains(@class,'elementor-post__title')]")
            name = PI._text(t[0]).strip() if t else ""
            ex = art.xpath(".//*[contains(@class,'elementor-post__excerpt')]")
            ex = PI._text(ex[0]) if ex else ""
            if not name or name in seen:
                continue
            seen.add(name)
            m = PLAN_LINE.search(ex)
            ims = PI._imgs(art, url)
            out.append(HX._row(unit_or_floorplan_label=name,
                               beds=("0" if m and m.group("beds").lower() in ("studio", "efficiency") else (m.group("beds") if m else "")),
                               baths=m.group("baths") if m else "", sqft=(m.group("sqft") or "").replace(",", "") if m else "",
                               layout_image_url=ims[0][0] if ims else "",
                               availability="page lists the plan with no price", price_status="not_publicly_listed"))
        if out:
            break
    return out


HX.EXTRACTORS["elementor_fp_posts"] = elementor_fp_posts


PAGE_ORDER = ("floorplans", "floorplans2", "fpdetail", "fingerprint", "home")


def attach_images(b, slug, rows, html_by_kind, meta, cfg, fetch=True):
    """Post-pass after any adapter: give rows without a layout image the plan image their page shows
    (plan_images.py). Hand-checked overrides: data/<campus>/plan_image_overrides.json {slug: {plan name: url}}.
    Returns (added, still_missing)."""
    import plan_images as PI
    pages_meta = meta.get("pages") or {}
    kinds = [k for k in PAGE_ORDER if k in html_by_kind] + [k for k in html_by_kind if k not in PAGE_ORDER and k.startswith("alt")]
    pages = [(html_by_kind[k], pages_meta.get(k) or pages_meta.get("floorplans") or b.get("website") or "") for k in kinds]
    ov_p = cfg["dir"] / "plan_image_overrides.json"
    ov = (json.loads(ov_p.read_text()).get(slug) or {}) if ov_p.exists() else {}
    ov = ov.get("plans", ov) if isinstance(ov, dict) and "plans" in ov else ov
    added = PI.attach_layout_images(rows, pages, fetch=HX.fetch if fetch else None, overrides=ov, verify=fetch)
    return added, sum(1 for r in rows if not r.get("layout_image_url"))


def weak_images(rows):
    return sum(1 for r in rows if "check by eye" in (r.get("layout_image_how") or ""))


PLAN_LINE = re.compile(
    r"(?P<beds>studio|efficiency|\d)\s*(?:bed(?:room)?s?|br|bd)\b[^\n$]{0,12}?(?P<baths>\d(?:\.\d)?)\s*(?:bath(?:room)?s?|bth|ba)\b"
    r"(?:[^\n$]{0,16}?(?P<sqft>[\d,]{3,5})\s*(?:sq\.?\s*ft|sqft|square feet|sf)\b)?", re.I)
PRICE = re.compile(r"\$\s?([\d,]{3,6})(?:\.\d\d)?")
# params.studio_lines (opt-in, Ohio State 2026-12-14, Makley Place): 'Studio | 1 Bath | 489 Sq. Ft.' has no 'bed' word
PLAN_LINE_STUDIO = re.compile(
    r"(?P<beds>studio|efficiency|\d)\s*(?:(?<=studio)|(?<=efficiency)|bed(?:room)?s?|br|bd)\b[^\n$]{0,12}?(?P<baths>\d(?:\.\d)?)\s*(?:bath(?:room)?s?|bth|ba)\b"
    r"(?:[^\n$]{0,16}?(?P<sqft>[\d,]{3,5})\s*(?:sq\.?\s*ft|sqft|square feet|sf)\b)?", re.I)


def text_plan_list(url, params):
    """Deterministic replacement for the LLM page read on simple sites. Many small sites (WordPress templates such as
    the RealPage-managed 'liveat<name>collegestation.com' group, Wix, Webflow) print each plan as
        <plan name>
        1 bed | 1 bath | 480 sqft
        [Starting at $X]
    Reads the saved floor-plans page text: the plan line gives beds/baths/sqft, the nearest non-empty line above is
    the name, a $ amount within the next 3 lines (or on the same line) is the price. No price -> unpriced row
    (these sites often publish none: 'contact us about availability'). Nothing is guessed."""
    pages = (open(f, errors="replace").read() for f in params.get("html_files") or [] if os.path.exists(f))
    return _text_plan_rows(pages)


SQFT_NEAR = re.compile(
    r"(?P<lo>[\d,]{3,5})(?:\s*[-–]\s*(?P<hi>[\d,]{3,5}))?\s*(?:sq\.?\s*ft|sqft|square feet|sf)\b", re.I)
# "Starting At $879-999" or "Starting At $989" on the lines under a plan (Olentangy Village, 2026-12-18).
PRICE_SPAN = re.compile(r"\$\s?(?P<lo>[\d,]{3,6})(?:\.\d\d)?(?:\s*[-–]\s*\$?\s?(?P<hi>[\d,]{3,6}))?")


def _text_plan_rows(pages, plan_line=None, card_facts=False):
    """Plan lines from page HTML; the first page that yields rows wins (shared by text_plan_list and text_plan_live).

    card_facts (opt-in): the bed line, the size, and the price are each their own line, and a price may be a
    starting range (`Starting At $879-999`, `313-525 Sq. Ft.`). The low number stays base_rent; a higher top is
    advertised_range so convert() keeps price_max."""
    from webtext import to_text
    PLAN_LINE = plan_line or globals()["PLAN_LINE"]
    out, seen = [], set()
    for html in pages:
        if not html:
            continue
        lines = [l.strip() for l in to_text(html, keep_links=False, limit=300000).split("\n")]
        lines = [l for l in lines if l]
        for i, l in enumerate(lines):
            m = PLAN_LINE.search(l)
            if not m:
                continue
            name = ""
            before = l[:m.start()].strip(" |·-–:")
            if len(before) >= 2:
                name = before
            else:
                for j in range(i - 1, max(-1, i - 3), -1):
                    if not PLAN_LINE.search(lines[j]) and not PRICE.search(lines[j]) and 1 < len(lines[j]) < 60:
                        name = lines[j]; break
            if JUNK_NAME.search(name or ""):
                name = ""
            beds = "0" if m.group("beds").lower() in ("studio", "efficiency") else m.group("beds")
            sqft = (m.group("sqft") or "").replace(",", "")
            price_hi = ""
            if card_facts:
                window = [l]
                for x in lines[i + 1:i + 4]:
                    if PLAN_LINE.search(x):
                        break
                    window.append(x)
                blob = " \n ".join(window)
                sm = SQFT_NEAR.search(blob)
                if sm:
                    lo_s = sm.group("lo").replace(",", "")
                    hi_s = (sm.group("hi") or "").replace(",", "")
                    sqft = f"{lo_s}-{hi_s}" if hi_s and hi_s != lo_s else lo_s
                pm = PRICE_SPAN.search(blob)
                price = HX._num(pm.group("lo")) if pm else ""
                price_hi = HX._num(pm.group("hi")) if pm and pm.group("hi") else ""
            else:
                pm = PRICE.search(l[m.end():]) or next((PRICE.search(x) for x in lines[i + 1:i + 4]
                                                        if PRICE.search(x) and not PLAN_LINE.search(x)), None)
                price = HX._num(pm.group(1)) if pm else ""
            if price != "" and price < HX.MIN_PLAUSIBLE_RENT:
                price = ""
                price_hi = ""
            ranged = price != "" and price_hi != "" and price_hi > price
            key = (name, beds, m.group("baths"), sqft, price, price_hi)
            if key in seen:
                continue
            seen.add(key)
            if ranged:
                avail = f"advertised range ${int(price)}-${int(price_hi)}; starting price as printed on the floor-plans page"
                basis = "advertised_range"
            elif price != "":
                avail = "price as printed on the floor-plans page"
                basis = "base"
            else:
                avail = "page lists the plan with no price"
                basis = ""
            out.append(HX._row(unit_or_floorplan_label=name or f"{beds} bed / {m.group('baths')} bath",
                               beds=beds, baths=m.group("baths"), sqft=sqft,
                               base_rent=price, price_basis=basis, availability=avail,
                               price_status="listed" if price != "" else "not_publicly_listed"))
        if out:
            break
    if len(out) > 60:            # a search/results page listing many buildings, not this building's plans
        return []
    return out


JUNK_NAME = re.compile(r"^\(img|^img\b|floor ?plan|view |coming soon|available|call for|button|^home$|-->|^\W*$|summary|"
                       r"show unavailable|pricing|ready for|^bed ?/ ?bath$|^\*", re.I)
HX.EXTRACTORS["text_plan_list"] = text_plan_list


def _vanilla_rent_rows(html, page_url):
    """Label/value floor-plan tables (Saddlewood Club, 2026-12-18).

    Each plan is four pairs, the value in <p align="right">:
        Bedrooms 1 / Bathrooms 1 / Sq. Ft.* 806 / Rent $899
    text_plan_live's line reader matches '1 Bedroom / 1 Bath' and then looks only
    three lines ahead, so the rent (four lines later, after Bedrooms / Bathrooms /
    Sq. Ft.) comes back empty. A page without a <p>Rent</p> pair is left to that reader.
    """
    import html as _html
    from urllib.parse import urljoin
    if not html or not re.search(r"<p>\s*Rent\s*</p>", html, re.I):
        return []
    pairs = _VANILLA_PAIR.findall(html)
    plans, cur = [], None

    def clean(s):
        return re.sub(r"\s+", " ", _html.unescape(s or "")).strip()

    for lab, val in pairs:
        key = clean(lab).rstrip("*").strip().lower()
        val = clean(val)
        if key.startswith("bedroom"):
            if cur and cur.get("rent") not in ("", None):
                plans.append(cur)
            cur = {"beds": re.sub(r"[^\d]", "", val), "baths": "", "sqft": "", "rent": ""}
        elif cur is None:
            continue
        elif key.startswith("bathroom"):
            cur["baths"] = re.sub(r"[^\d.]", "", val)
        elif key.startswith("sq"):
            cur["sqft"] = re.sub(r"[^\d]", "", val)
        elif key == "rent":
            cur["rent"] = HX._num(val)
            plans.append(cur)
            cur = None
    if not any(p.get("rent") not in ("", None) for p in plans):
        return []
    imgs = re.findall(r'href="([^"]*floorplans/[^"]+)"[^>]*>([^<]{0,90})</a>', html, re.I)
    used = set()
    rows = []
    for p in plans:
        img = ""
        for i, (href, cap) in enumerate(imgs):
            if i in used:
                continue
            sm = re.search(r"(\d[\d,]*)\s*sq", cap, re.I)
            cap_sq = re.sub(r"[^\d]", "", sm.group(1)) if sm else ""
            if p["sqft"] and cap_sq == p["sqft"]:
                img = urljoin(page_url, href.strip())
                used.add(i)
                break
        price = p["rent"] if p["rent"] != "" and p["rent"] >= HX.MIN_PLAUSIBLE_RENT else ""
        rows.append(HX._row(
            unit_or_floorplan_label=f"{p['beds']} bed / {p['baths']} bath",
            beds=p["beds"], baths=p["baths"], sqft=p["sqft"],
            base_rent=price, price_basis="base" if price != "" else "",
            availability="price as printed on the floor-plans page" if price != "" else "page lists the plan with no price",
            layout_image_url=img,
            price_status="listed" if price != "" else "not_publicly_listed"))
    return rows


_VANILLA_PAIR = re.compile(
    r"<p>\s*([^<]{1,40}?)\s*</p>[\s\S]{0,600}?<p align=\"right\">\s*([^<]{1,24}?)\s*</p>", re.I)


def _attach_named_plan_images(html, rows, page_url):
    """data-src plan drawings whose alt is the plan name (Olentangy `1023x768G` images). Missing placeholders are skipped."""
    import html as _html
    from urllib.parse import urljoin
    found = {}
    for src, alt in re.findall(r'data-src="([^"]+)"[^>]*alt="([^"]*)"', html or ""):
        if "missing.png" in src or "/1023x768G/" not in src:
            continue
        name = " ".join(_html.unescape(alt).split())
        found.setdefault(name, urljoin(page_url, src))
    for r in rows:
        label = " ".join((r.get("unit_or_floorplan_label") or "").split())
        if label in found and not r.get("layout_image_url"):
            r["layout_image_url"] = found[label]
    return rows


def text_plan_live(url, params):
    """text_plan_list on the LIVE page: fetch params.urls (or url) with the pipeline's HTTP client and read printed plan
    lines. Production-safe replacement for text_plan_list, which reads saved HTML and is refused in refresh runs.
    Added 2026-11-25: 19 A&M sites gave the same rows live as from their saved copies.
    A page with Bedrooms/Bathrooms/Sq. Ft./Rent pairs (Saddlewood) is read from those pairs.
    params.card_facts (Olentangy Village, 2026-12-18): size and a starting range sit on the next lines, and the
    1023x768 plan drawing is attached when its alt is the plan name."""
    # params.render (opt-in, ASU 2026-12-14): the plan cards are drawn by script, so read the headless-rendered page.
    get = _rendered if params.get("render") else HX.fetch
    urls = [u for u in (params.get("urls") or [url]) if u]
    pages = [get(u) or "" for u in urls]
    if pages and not params.get("render") and not params.get("card_facts"):
        vanilla = _vanilla_rent_rows(pages[0], urls[0])
        if vanilla:
            return vanilla
    rows = _text_plan_rows(pages, PLAN_LINE_STUDIO if params.get("studio_lines") else None,
                           card_facts=bool(params.get("card_facts")))
    if params.get("card_facts") and pages:
        _attach_named_plan_images(pages[0], rows, urls[0])
    return rows


HX.EXTRACTORS["text_plan_live"] = text_plan_live


def _rendered(url, selector=None, wait_ms=0):
    """Live page after its scripts ran (headless Chromium via render.js). Not cached: refresh runs need today's page.
    selector / wait_ms are opt-in: a non-interactive SiteGround check needs the floor-plan node, not a 3.5 s dump.
    Callers with neither argument keep the old wait."""
    import os, subprocess, tempfile
    out = Path(tempfile.mkdtemp()) / "page.html"
    npm_root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    env = {**os.environ, "NODE_PATH": npm_root}
    if selector:
        env["RENDER_SELECTOR"] = selector
    if wait_ms:
        env["RENDER_WAIT_MS"] = str(int(wait_ms))
    subprocess.run(["node", str(Path(__file__).resolve().parent / "render.js"), url, str(out)], capture_output=True,
                   timeout=150, env=env)
    return out.read_text(errors="replace") if out.exists() else ""


def _bot_challenge(h):
    """True when the body is a check we do not clear (SiteGround robot screen, Cloudflare interstitial)."""
    return bool(re.search(r"sgcaptcha|robot challenge|complete the captcha|just a moment|cf-challenge|attention required",
                          h or "", re.I))


CARD_BEDS = re.compile(r"^[•·]?\s*(studio|\d)\s*bed(?:room)?s?$", re.I)
CARD_BATHS = re.compile(r"^[•·]?\s*(\d(?:\.\d)?)\s*bath(?:room)?s?$", re.I)
CARD_SQFT = re.compile(r"^[•·]?\s*([\d,]{3,5})\s*(?:sq\.?\s*ft\.?|sqft|sf)$", re.I)
CARD_COMBO = re.compile(r"^(studio|\d)\s*bed(?:room)?s?\s*[,|/]?\s*(\d(?:\.\d)?)\s*bath(?:room)?s?\s*[,|/]?\s*(?:([\d,]{3,5})\s*sq\.?\s*ft\.?)?$", re.I)
CARD_PRICE = re.compile(r"^[•·\-]?\s*(?:starting at\s*)?\$\s?([\d,]{3,6})(?:\s*[-–]\s*\$\s?([\d,]{3,6}))?\s*(?:/\s*month|/mo)?$", re.I)


def bullet_cards(url, params):
    """Webflow / site-builder floor-plan cards that print each fact on its own line (Lory of Bryan, The Point on Redmond,
    Hunters Point - one template, 2026-12-03):
        A1 / [1 Available] / • 1 Bedroom / • 1 Bathroom / • 623 sq ft / [• $660 - $947/ month | • Call for pricing]
    Plain HTTP first; when the cards are filled by script, the rendered page. The same card list is often printed twice
    (desktop + mobile), so the first copy of each plan name wins."""
    from webtext import to_text
    h = HX.fetch(url)
    if not any(CARD_BEDS.match(l.strip()) or CARD_COMBO.match(l.strip()) for l in to_text(h or "").split("\n")):
        h = _rendered(url)
    lines = [l.strip() for l in to_text(h or "").split("\n") if l.strip()]
    rows, seen = [], set()
    for i, l in enumerate(lines):
        c = CARD_COMBO.match(l)
        if c and i >= 2:
            # "ASPEN / $710 / 4 BED 4.5 BATH 2,400 SQ.FT." (Resident360 sites: The Reserve at College Station)
            pr = CARD_PRICE.match(lines[i - 1])
            label = lines[i - 2] if pr else lines[i - 1]
            if label and len(label) <= 40 and label not in seen and not CARD_PRICE.match(label):
                seen.add(label)
                lo = float(pr.group(1).replace(",", "")) if pr else None
                hi = float(pr.group(2).replace(",", "")) if pr and pr.group(2) else None
                rows.append({"unit_or_floorplan_label": label.title() if label.isupper() else label,
                             "beds": 0 if c.group(1).lower() == "studio" else int(c.group(1)), "baths": float(c.group(2)),
                             "sqft": int(c.group(3).replace(",", "")) if c.group(3) else None, "base_rent": lo,
                             "availability": f"advertised range ${int(lo)}-${int(hi)}" if lo and hi and hi > lo else None,
                             "price_status": "advertised" if lo else "not_publicly_listed", "source_url": url})
            continue
        m = CARD_BEDS.match(l)
        if not m or i + 1 >= len(lines) or not CARD_BATHS.match(lines[i + 1]):
            continue        # a card states beds then baths; a bare "1 Bedroom" heading is a plan name, not a fact
        j, pre_price = i - 1, None
        while j >= 0 and (re.match(r"^\d+\s+available$|^(only\s+)?\d+\s+left|^\(img", lines[j], re.I)
                          or CARD_PRICE.match(lines[j])):
            pre_price = pre_price or CARD_PRICE.match(lines[j])
            j -= 1
        label = lines[j] if j >= 0 else ""
        if not label or len(label) > 40 or CARD_PRICE.match(label) or label.startswith(("[", "•")):
            continue
        beds = 0 if m.group(1).lower() == "studio" else int(m.group(1))
        baths = sqft = lo = hi = None
        avail = lines[i - 1] if re.match(r"^\d+\s+available$", lines[i - 1], re.I) else None
        for k in lines[i + 1:i + 5]:
            if CARD_BATHS.match(k):
                baths = float(CARD_BATHS.match(k).group(1))
            elif CARD_SQFT.match(k):
                sqft = int(CARD_SQFT.match(k).group(1).replace(",", ""))
            elif CARD_PRICE.match(k):
                mm = CARD_PRICE.match(k)
                lo = float(mm.group(1).replace(",", ""))
                hi = float(mm.group(2).replace(",", "")) if mm.group(2) else None
            elif CARD_BEDS.match(k):
                break
        if lo is None and pre_price:          # Resident360 cards print the price above the facts
            lo = float(pre_price.group(1).replace(",", ""))
            hi = float(pre_price.group(2).replace(",", "")) if pre_price.group(2) else None
        if label in seen:
            continue
        seen.add(label)
        rows.append({"unit_or_floorplan_label": label, "beds": beds, "baths": baths, "sqft": sqft,
                     "base_rent": lo, "availability": (f"advertised range ${int(lo)}-${int(hi)}" if lo and hi and hi > lo
                                                       else avail or ("Call for pricing" if lo is None else None)),
                     "price_status": "advertised" if lo else "not_publicly_listed", "source_url": url})
    return rows


HX.EXTRACTORS["bullet_cards"] = bullet_cards


def lv_fp_ajax(url, params):
    """Landmark 'lv-master-template' WordPress sites (The Heights at College Station, 2026-11-25): the floor-plans page
    is an empty shell; floorplan.js POSTs action=fp_submit_search to /wp-admin/admin-ajax.php (no nonce) and gets the
    cards back as HTML. Each .floorplan-listing__card has the name (h3), 'N BR | N BA', 'N SF', 'Starting at $X'
    and the plan image. Plain HTTP, no browser."""
    import urllib.request, urllib.parse
    u = urllib.parse.urlparse(url)
    endpoint = f"{u.scheme}://{u.netloc}/wp-admin/admin-ajax.php"
    body = urllib.parse.urlencode({"action": "fp_submit_search", "sort": "", "order": ""}).encode()
    req = urllib.request.Request(endpoint, data=body, headers={
        "User-Agent": HX.UA, "X-Requested-With": "XMLHttpRequest",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "Referer": url})
    with urllib.request.urlopen(req, timeout=30) as r:
        h = r.read().decode("utf-8", errors="replace")
    return lv_fp_rows(h)


def lv_fp_rows(h):
    from lxml import html as LH
    if "floorplan-listing__card" not in (h or ""):
        return []
    doc = LH.fromstring(h)
    out = []
    for card in doc.xpath('//div[contains(@class,"floorplan-listing__card")]'):
        name = " ".join(" ".join(card.xpath('.//h3[contains(@class,"floorplan-listing__name")]//text()')).split())
        det = " ".join(" ".join(card.xpath('.//div[contains(@class,"floorplan-listing__details")]//text()')).split())
        if not name:
            continue
        bb = re.search(r"(\d+|studio)\s*BR\s*\|?\s*([\d.]+)\s*BA", det, re.I)
        if not bb:
            # The Jay (2026-12-18) prints studios as "Studio | 1 BA", with no "BR".
            bb = re.search(r"\b(studio)\b\s*\|?\s*([\d.]+)\s*BA", det, re.I)
        sf = re.search(r"([\d,]+)\s*SF", det)
        pm = re.search(r"\$\s?([\d,]+)", det)
        price = HX._num(pm.group(1)) if pm else ""
        sold = card.get("data-sold") == "1" or re.search(r"sold out", det, re.I)
        img = (card.xpath('.//div[contains(@class,"floorplan-listing__image")]//img/@src') or [""])[0]
        beds = (bb.group(1) if bb else "")
        out.append(HX._row(unit_or_floorplan_label=name, beds="0" if beds.lower() == "studio" else beds,
                           baths=bb.group(2) if bb else "", sqft=sf.group(1).replace(",", "") if sf else "",
                           base_rent=price, price_basis="base" if price != "" else "",
                           availability="sold out" if sold else ("starting at" if price != "" else ""),
                           layout_image_url=img,
                           price_status="listed" if price != "" else "not_publicly_listed"))
    return out


HX.EXTRACTORS["lv_fp_ajax"] = lv_fp_ajax


def _webflow_fs_rows(html, url):
    """Finsweet/Webflow CMS floor-plan cards (The Lofts at Wolf Pen Creek, 2026-12-18).

    Each w-dyn-item prints the plan name, 'N Bedroom', bath, sqft, then one or two
    rents as a label ('Classic $' / 'Renovated $') beside a numeric Room field.
    The prospect portal for this community is a Cloudflare 403 from this VM; these
    figures are on the marketing floor-plans page. A card that is not this shape
    is skipped, so other Webflow collections are not read by accident.
    """
    rows = []
    for it in re.split(r'<div role="listitem" class="w-dyn-item">', html or "")[1:]:
        if "floorplan_item" not in it[:2000] and "heading-style-h4" not in it[:4000]:
            continue
        name_m = re.search(r"<h3[^>]*>([^<]+)</h3>", it)
        if not name_m:
            continue
        name = re.sub(r"\s+", " ", name_m.group(1)).strip()
        fields = [(k, v.strip()) for k, v in re.findall(r'fs-cmsfilter-field="([^"]+)"[^>]*>\s*([^<]*)', it)]
        room = next((v for k, v in fields if k == "Room" and re.search(r"bed", v, re.I)), "")
        bath = next((v for k, v in fields if k == "Bath"), "")
        sqft = re.sub(r"[^\d]", "", next((v for k, v in fields if k.upper() == "SQFT"), ""))
        flags = [v for k, v in fields if k.lower() == "available" and v.strip()]
        available = flags[-1].lower() == "true" if flags else True
        bm = re.search(r"(\d+)\s*Bedroom", room, re.I)
        beds = bm.group(1) if bm else ("0" if re.search(r"studio", room, re.I) else "")
        prices = [v for k, v in fields if k == "Room" and re.fullmatch(r"[\d,]+", v.strip())]
        tiers = [re.sub(r"\s+", " ", t).strip().rstrip("$").strip()
                 for t in re.findall(r'class="text-block-2[^"]*">\s*([^<]*\$)\s*<', it)]
        img_m = re.search(r'<img\b[^>]*\bsrc="([^"]+)"[^>]*\bclass="floorplan_image"', it)
        if not img_m:
            img_m = re.search(r'<img\b[^>]*\bclass="floorplan_image"[^>]*\bsrc="([^"]+)"', it)
        img = img_m.group(1) if img_m else ""
        bed_note = room if re.search(r"\d+\s*Beds\b", room) else ""
        state = "available" if available else "not available"
        if not prices:
            rows.append(HX._row(
                unit_or_floorplan_label=name, beds=beds, baths=bath, sqft=sqft,
                availability=(f"{bed_note} — {state}" if bed_note else state),
                layout_image_url=img, price_status="not_publicly_listed"))
            continue
        for i, raw in enumerate(prices):
            tier = tiers[i] if i < len(tiers) else ""
            price = HX._num(raw)
            ok = price != "" and price >= HX.MIN_PLAUSIBLE_RENT
            avail = f"{bed_note} — {state}" if bed_note else state
            rows.append(HX._row(
                unit_or_floorplan_label=f"{name} ({tier})" if tier else name,
                beds=beds, baths=bath, sqft=sqft,
                base_rent=price if ok else "", price_basis="base" if ok else "",
                availability=avail, layout_image_url=img,
                price_status="listed" if ok else "not_publicly_listed"))
    return rows


def webflow_fs_floorplans(url, params):
    return _webflow_fs_rows(HX.fetch(url), url)


HX.EXTRACTORS["webflow_fs_floorplans"] = webflow_fs_floorplans


_wp_entrata_json = HX.wp_entrata_json


def wp_entrata_json(url, params):
    """GMH / theme entrata categories, with an opt-in to drop a generic rate label.

    The synced reader appends every rate label, so a feed whose only label is
    'Starting at' stores 'S1 (Starting at)'. params.drop_generic_rate_label keeps
    the plan name. Other pins do not set it, and their labels stay as the synced
    reader wrote them."""
    rows = _wp_entrata_json(url, params)
    if not (params or {}).get("drop_generic_rate_label"):
        return rows
    for r in rows:
        r["unit_or_floorplan_label"] = re.sub(
            r" \((?:Starting at|From)\)$", "", r.get("unit_or_floorplan_label") or "")
    return rows


HX.wp_entrata_json = wp_entrata_json
HX.EXTRACTORS["wp_entrata_json"] = wp_entrata_json


def leaseleads_embed(url, params):
    """LeaseLeads iframe (embed.leaseleads.co/<property-uuid>/floor-plans), e.g. The Landing College Station 2026-11-25.
    The iframe answers 403 without the property site as Referer and 200 with it. Its HTML carries the whole plan list
    as HTML-escaped JSON ("floorPlans":[{name, bedrooms, bathrooms, price_min, price_max, size, status, images}]).
    params.embed_url, or the iframe src found on the page at url. Plain HTTP, no browser."""
    import html as H, urllib.request
    emb = params.get("embed_url")
    if not emb:
        page = HX.fetch(url)
        m = re.search(r"embed\.leaseleads\.co/([0-9a-f-]{36})/floor-plans", page) or \
            re.search(r"LeaseLeadsEmbed\(\s*['\"]([0-9a-f-]{36})['\"]", page)
        if not m:
            return []
        emb = f"https://embed.leaseleads.co/{m.group(1)}/floor-plans"
    req = urllib.request.Request(emb, headers={"User-Agent": HX.UA, "Referer": url, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=30) as r:
        h = H.unescape(r.read().decode("utf-8", errors="replace"))
    i = h.find('"floorPlans":[')
    if i < 0:
        return []
    plans, _ = json.JSONDecoder().raw_decode(h[i + len('"floorPlans":'):])
    out = []
    for f in plans:
        lo, hi = f.get("price_min"), f.get("price_max")
        lo_f = f.get("price_min_with_fees")
        sq = re.search(r"[\d,]+", str(f.get("size") or f.get("size_min") or ""))
        img = next((x.get("url") for x in f.get("images") or [] if isinstance(x, dict) and x.get("url")), "")
        out.append(HX._row(unit_or_floorplan_label=(f.get("name") or "").strip(),
                           beds=str(f.get("bedrooms") if f.get("bedrooms") is not None else ""),
                           baths=str(f.get("bathrooms") if f.get("bathrooms") is not None else ""),
                           sqft=sq.group(0).replace(",", "") if sq else "",
                           base_rent=lo if lo else "", total_price_with_mandatory_fees=lo_f if lo_f else "",
                           price_basis="total" if lo_f else ("base" if lo else ""),
                           availability=" — ".join(x for x in [f.get("status") or "",
                                                               f"up to ${hi}" if hi and hi != lo else ""] if x),
                           layout_image_url=img,
                           price_status="listed" if lo or lo_f else "not_publicly_listed"))
    return out


HX.EXTRACTORS["leaseleads_embed"] = leaseleads_embed


def inventory_models(url, params):
    """Sites whose /models page embeds an "$inventory" store (Limestone Terrace, Razz; ResMan leasing behind it).
    The page HTML holds "models":[{id, label, beds, baths, sqft{min,max}, rent{min,max}, images[uploadcare]}]; the
    visible cards are drawn from it by JS, so text parsing finds nothing. Plain HTTP, no browser. 2026-11-25."""
    h = HX.fetch(url)
    i = h.find('"models":[{')
    if i < 0:
        return []
    models, _ = json.JSONDecoder().raw_decode(h[i + len('"models":'):])
    out = []
    # params.tag (opt-in, Ohio State 2026-12-14): a manager's /models page lists several communities, each model
    # tagged with its community ("tags": ["Grandview Village"]); keep only that tag. Rent -1 / 0 means no price.
    tag = (params or {}).get("tag")
    for m in models:
        if not isinstance(m, dict) or m.get("disabled") is True:
            continue
        if tag and (tag not in (m.get("tags") or []) or not m.get("label")):
            continue
        rent, sq = m.get("rent") or {}, m.get("sqft") or {}
        lo, hi = rent.get("min"), rent.get("max")
        if isinstance(lo, (int, float)) and lo <= 0:
            lo = hi = None
        # params.image_base (opt-in, Valencia at Doral 2026-12-15): ucarecdn.com answers 404, the page itself uses its own host
        img = next((f"{(params or {}).get('image_base') or 'https://ucarecdn.com/'}{x['uuid']}/" for x in m.get("images") or []
                    if isinstance(x, dict) and x.get("uuid")), "")
        label = " ".join(x for x in [str(m.get("id") or ""), f"({m['label']})" if m.get("label") else ""] if x)
        out.append(HX._row(unit_or_floorplan_label=label, beds=str(m.get("beds", "")), baths=str(m.get("baths", "")),
                           sqft=str(sq.get("min") or ""), base_rent=lo if lo else "",
                           price_basis="base" if lo else "",
                           availability=f"up to ${hi}" if hi and hi != lo else "",
                           concessions_raw=m.get("special") or "",
                           layout_image_url=img,
                           price_status="listed" if lo else "not_publicly_listed"))
    return out


HX.EXTRACTORS["inventory_models"] = inventory_models


def swifty_fp_ajax(url, params):
    """beSwifty WordPress sites (West University Gardens, 2026-11-25; plugin path wp-content/plugins/beswifty-core):
    the floor-plans page loads its cards by POSTing action=swifty_floorplan_section_details_with_ajax,
    pageType=floorplans to /wp-admin/admin-ajax.php (no nonce). Each card is div.single-floorplan with
    listing-sqft / listing-price attributes, an 'N-bed' class and an h3.flp-title. 'Call for Pricing' -> unpriced.
    Plain HTTP, no browser."""
    import urllib.request, urllib.parse
    from lxml import html as LH
    u = urllib.parse.urlparse(url)
    body = urllib.parse.urlencode({"action": "swifty_floorplan_section_details_with_ajax",
                                   "pageType": "floorplans", "nocache": "1"}).encode()
    req = urllib.request.Request(f"{u.scheme}://{u.netloc}/wp-admin/admin-ajax.php", data=body, headers={
        "User-Agent": HX.UA, "X-Requested-With": "XMLHttpRequest", "Referer": url,
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"})
    with urllib.request.urlopen(req, timeout=30) as r:
        h = r.read().decode("utf-8", errors="replace")
    if "single-floorplan" not in h:
        return []
    out, seen = [], set()
    for card in LH.fromstring(h).xpath('//div[contains(concat(" ", normalize-space(@class), " "), " single-floorplan ")]'):
        name = " ".join(" ".join(card.xpath('.//h3[contains(@class,"flp-title")]//text()')).split())
        if not name or (card.get("data_id"), name) in seen:
            continue
        seen.add((card.get("data_id"), name))
        cls = card.get("class") or ""
        bm = re.search(r"\b(\d+)-bed\b", cls)
        beds = bm.group(1) if bm else ("0" if re.search(r"studio", name, re.I) else "")
        ba = re.search(r"([\d.]+)\s*bath", name, re.I)
        price = HX._num((card.get("listing-price") or "").strip()) if (card.get("listing-price") or "").strip() else ""
        if price != "" and price < HX.MIN_PLAUSIBLE_RENT:
            price = ""
        sqft = re.sub(r"[^\d]", "", card.get("listing-sqft") or "")
        avail = " ".join(" ".join(card.xpath('.//*[contains(@class,"flp-availability")]//text()')).split())
        img = (card.xpath('.//img/@src') or [""])[0]
        out.append(HX._row(unit_or_floorplan_label=name, beds=beds, baths=ba.group(1) if ba else "", sqft=sqft,
                           base_rent=price, price_basis="base" if price != "" else "",
                           availability=avail, layout_image_url=img,
                           price_status="listed" if price != "" else "not_publicly_listed"))
    return out


HX.EXTRACTORS["swifty_fp_ajax"] = swifty_fp_ajax


CG_SYNERGY = "https://cgsynergyapi-prod.wonderfulisland-00679a9d.centralus.azurecontainerapps.io/api/community/"


def cg_synergy(url, params):
    """'CG Synergy' community API, used by one manager's student sites (Rev Northgate = revstudentliving.com,
    The Tradition = live12north.com). Found 2026-11-17 in Chrome: the floor-plans page calls
    GET <CG_SYNERGY>/<site domain> and draws its cards from floorPlans[] (name, bedroomCount, bathroomCount,
    squareFeet, marketRent, unitsAvailable, unitTypeNextLeaseDate, specials). Not behind Cloudflare, no key."""
    dom = params.get("domain") or urlparse(url).netloc.replace("www.", "")
    d = json.loads(HX.fetch(CG_SYNERGY + dom))
    rows = []
    for f in d.get("floorPlans") or []:
        if f.get("isDisabled"):
            continue
        rent = HX._num(f.get("marketRent"))
        ok = rent != "" and rent >= HX.MIN_PLAUSIBLE_RENT
        sp = "; ".join(str(s.get("description") or s.get("name") or s) for s in (f.get("specials") or []))
        # files[] = [{"fileType": "Floorplan", "source": <url>, ...}]. Until 11-24 this read "url"/"fileUrl" (keys the
        # API never sends), so every CG Synergy plan (12 North, Rev Northgate: 33 plans) came back without an image.
        files = [x for x in (f.get("files") or []) if isinstance(x, dict) and x.get("isActive", True)]
        files.sort(key=lambda x: (str(x.get("fileType", "")).lower() != "floorplan"))
        img = next((x.get("source") or x.get("url") or x.get("fileUrl") for x in files), "") or ""
        rows.append(HX._row(unit_or_floorplan_label=f.get("name", ""), beds=f.get("bedroomCount", ""),
                            baths=f.get("bathroomCount", ""), sqft=f.get("squareFeet") or "",
                            base_rent=rent if ok else "", price_basis="base" if ok else "",
                            concessions_raw=sp, availability=" — ".join(x for x in [
                                f"{f['unitsAvailable']} of {f.get('unitCount')} available" if f.get("unitsAvailable") is not None else "",
                                f"next lease {f['unitTypeNextLeaseDate']}" if f.get("unitTypeNextLeaseDate") else ""] if x),
                            layout_image_url=img, price_status="listed" if ok else "not_publicly_listed"))
    return rows


HX.EXTRACTORS["cg_synergy"] = cg_synergy


def pella_search(url, params):
    """Pella Company (pellaco.com, Drupal; Ohio State 2026-12-14). Every rentable unit is its own node; the site search
    /property-search?keys=<words> lists them as teasers: title (address + apt), '<N> Bedroom(s)' / 'Efficiency',
    '$X /month', 'Available <date>' or class not-available (leased; the teaser still shows its rent). The unfiltered
    list hides some units, so search by keyword. params.keys = search words (street number + name),
    params.address_match = title prefixes to keep (normalised: lower case, no dots), so '30 e lane' does not take
    '130 E Woodruff'. One row per unit, whole-unit rent. Plain HTTP; teasers carry no baths or sqft."""
    import html as _h
    from urllib.parse import quote_plus
    origin = re.match(r"(https?://[^/]+)", url).group(1)
    norm = lambda s: " ".join(re.sub(r"[.,]", " ", s or "").lower().split())
    match = [norm(m) for m in params.get("address_match") or []]
    rows, seen = [], set()
    for page in range(0, 12):
        h = HX.fetch(f"{origin}/property-search?keys={quote_plus(params['keys'])}&page={page}")
        # Drupal sometimes prefixes the teaser href with /index.php (855 Chambers, 2026-12-18). Those cards are the
        # same units; dropping them looked like six listings had left the building.
        cards = re.findall(
            r'<a href="((?:/index\.php)?/properties/[^"]+)" class="property-teaser([^"]*)">(.*?)</a>',
            h or "", re.S)
        new = []
        for href, cls, body in cards:
            href = re.sub(r"^/index\.php", "", href)
            if href not in seen:
                new.append((href, cls, body))
        if not new:
            break                       # past the last page Drupal repeats the last one
        for href, cls, body in new:
            seen.add(href)
            t = re.search(r"<h2><span>(.*?)</span>", body, re.S)
            title = " ".join(_h.unescape(re.sub(r"<[^>]+>", " ", t.group(1))).split()) if t else ""
            if match and not any(norm(title).startswith(m) for m in match):
                continue
            kind = re.search(r"<strong>(.*?)</strong>", body, re.S)
            kind = " ".join(re.sub(r"<[^>]+>", " ", kind.group(1)).split()) if kind else ""
            bm = re.match(r"(\d+)", kind)
            beds = bm.group(1) if bm else ("0" if re.search(r"efficiency|studio", kind, re.I) else "")
            pm = re.search(r"\$\s?([\d,]+(?:\.\d\d)?)\s*/\s*month", body)
            rent = HX._num(pm.group(1)) if pm else ""
            av = re.search(r'available-date">(.*?)<', body)
            avail = av.group(1).strip() if av else ("not available (leased); rent as listed" if "not-available" in cls else "")
            rows.append(HX._row(unit_or_floorplan_label=title, beds=beds, base_rent=rent,
                                price_basis="base" if rent != "" else "",
                                availability=avail + (f" [{kind}]" if kind and not bm else ""),
                                price_status="listed" if rent != "" else "not_publicly_listed"))
    return rows


HX.EXTRACTORS["pella_search"] = pella_search

RE_CARD = re.compile(r"\$([\d,]{3,6})(?:\.\d\d)?\s+(?:Apartment|House|Townhouse|Townhome|Condo|Duplex|Single[- ]Family|Room)?\s*"
                     r"([^$]{5,120}?)\s+(Studio|\d+)\s*bed\s+(\d+(?:\.\d+)?)\s*bath", re.I)


def rentengine_rendered(url, params):
    """RentEngine listing embed (rentengine.io/c/<account>?multifamilyPropertyIds=<uuid>; Peak Property Group sites
    Chambers and East Village, Ohio State 2026-12-14). rentengine.io answers plain HTTP with a Vercel checkpoint (429),
    so the embed is read headless (shared browser). Each card prints one line:
    '[special] [Available: 3/18/2027] $1,090 Apartment 980 King Ave #103 Columbus, Ohio 43212 1 bed 1 bath'.
    One row per listed unit (whole-unit rent); the multifamilyPropertyIds filter in the URL keeps one building."""
    from webtext import to_text
    rows = []
    for line in to_text(_rendered(url) or "", limit=300000).split("\n"):   # a card is one <a>: one line
        line = " ".join(line.split())
        m = RE_CARD.search(line)
        if not m:
            continue
        av = re.search(r"Available:\s*(\S+)", line)
        sp = line[:line.find("$" + m.group(1))].replace(av.group(0) if av else "", "").strip() if line.find("$" + m.group(1)) > 0 else ""
        rent = HX._num(m.group(1))
        rows.append(HX._row(unit_or_floorplan_label=m.group(2).strip(), beds="0" if m.group(3).lower() == "studio" else m.group(3),
                            baths=m.group(4), base_rent=rent, price_basis="base",
                            concessions_raw=sp, availability=("available " + av.group(1)) if av else "available now",
                            price_status="listed"))
    return rows


HX.EXTRACTORS["rentengine_rendered"] = rentengine_rendered


def text_regex(url, params):
    """Small first-party sites that print plans as prose or 'Label: value' cards no other parser reads (Ohio State
    2026-12-14: Valencia on High 'Bedrooms: 1 Bathroom: 1 Square Feet: 538 $1,320 - $1,400', Landis Properties
    '2-Bedroom Flat Rent $900', OSU Gateway rate table). The config carries the pattern: params.patterns is a list of
    {pattern, name?, beds?, baths?, note?}; each pattern is a regex with optional named groups name / beds / baths /
    sqft / price / price_hi, run over the live page text (whitespace collapsed to single spaces) of params.urls or url.
    params.section = [start, end] substrings cut a multi-building page to one building. Fixed name/beds/baths in a
    pattern entry fill what the regex does not capture. A layout change gives 0 rows (the refresh flags it)."""
    from webtext import to_text
    rows = []
    for u in params.get("urls") or [url]:
        t = " ".join(to_text(HX.fetch(u) or "", keep_links=False, limit=300000).split())
        sec = params.get("section")
        if sec:
            i = t.find(sec[0])
            if i < 0:
                continue
            j = t.find(sec[1], i + len(sec[0])) if len(sec) > 1 and sec[1] else -1
            t = t[i:j] if j > 0 else t[i:]
        for p in params["patterns"]:
            for m in re.finditer(p["pattern"], t, re.I):
                g = {k: (v or "").strip() for k, v in m.groupdict().items()}
                beds = g.get("beds") or str(p.get("beds", ""))
                beds = "0" if beds.lower() in ("studio", "efficiency") else beds
                lo, hi = HX._num(g.get("price")), HX._num(g.get("price_hi"))
                if lo != "" and lo < HX.MIN_PLAUSIBLE_RENT:
                    lo = ""
                rng = lo != "" and hi != "" and hi > lo
                rows.append(HX._row(unit_or_floorplan_label=g.get("name") or p.get("name") or f"{beds} bed",
                                    beds=beds, baths=g.get("baths") or str(p.get("baths", "")),
                                    sqft=(g.get("sqft") or "").replace(",", ""), base_rent=lo,
                                    price_basis="base" if lo != "" else "",
                                    availability="; ".join(x for x in [f"advertised range ${int(lo)}-${int(hi)}" if rng else "",
                                                                      p.get("note", "")] if x)
                                    or ("price as printed on the page" if lo != "" else "page lists the plan with no price"),
                                    price_status="listed" if lo != "" else "not_publicly_listed"))
    return rows


HX.EXTRACTORS["text_regex"] = text_regex


def webflow_unit_listings(url, params):
    """Webflow CMS unit list with Finsweet filter fields (fs-cmsfilter-field="name|address|rent-fall|rent-fall-btb|
    available"), paged with ?<id>_page=N. A realtor's list covers many buildings: keep items whose address field equals
    one of params.address_match (exact, case and punctuation ignored). By-the-bed units (is-btb true) carry the per-bed
    price; others the whole-unit rent. available=false is kept, marked leased. Added 2026-12-14 for Ohio State
    (hometeamproperties.net, six buildings on one list)."""
    import html as _h, time
    norm = lambda s: re.sub(r"[^a-z0-9 ]", "", re.sub(r"\bavenue\b", "ave", re.sub(r"\bstreet\b", "st", (s or "").lower()))).split()
    want = [norm(a) for a in params.get("address_match") or []]
    rows, page_url, seen_pages = [], url, set()
    for _ in range(int(params.get("max_pages", 12))):
        if page_url in seen_pages:
            break
        seen_pages.add(page_url)
        h = HX.fetch(page_url)
        for part in re.split(r'(?=<div role="listitem" class="[^"]*w-dyn-item)', h)[1:]:
            f = lambda k: (lambda m: _h.unescape(m.group(1)).strip() if m else "")(re.search(r'fs-cmsfilter-field="%s"[^>]*>([^<]*)<' % k, part))
            c = lambda k: (lambda m: _h.unescape(m.group(1)).strip() if m else "")(re.search(r'class="%s"[^>]*>([^<]*)<' % k, part))
            name, addr = f("name"), f("address")
            if not name or (want and norm(addr) not in want):
                continue
            btb = c("is-btb w-embed").lower() == "true"
            rent = HX._num(f("rent-fall-btb") if btb else f("rent-fall"))
            avail = f("available").lower()
            rows.append(HX._row(unit_or_floorplan_label=name, beds=c("bedroom-count"), baths=c("bathroom-count"),
                                base_rent=rent, price_basis="base" if rent != "" else "",
                                availability="; ".join(x for x in ["per bed, per month" if btb else "per unit, per month",
                                                                   "fall: available" if avail == "true" else "fall: leased (shown with 'Show Unavailable Units')" if avail == "false" else ""] if x),
                                price_status="listed" if rent != "" else "not_publicly_listed"))
        nxt = re.search(r'<a[^>]+href="(\?[a-z0-9]+_page=\d+)"[^>]*class="[^"]*w-pagination-next', h) or \
            re.search(r'class="[^"]*w-pagination-next[^"]*"[^>]*href="(\?[a-z0-9]+_page=\d+)"', h)
        if not nxt:
            break
        page_url = url.split("?")[0] + _h.unescape(nxt.group(1))
        time.sleep(2)
    return rows


HX.EXTRACTORS["webflow_unit_listings"] = webflow_unit_listings


def realpage_cms_site(url, params):
    """RealPage CMS (.aspx) site, as realpage_cms_proxy, but the way the site's own floorplan-2.js asks: GetUnits with
    available=true (the legacy call also returns every LEASED unit with its rent: 200+ rows for a building with 10
    vacancies), and for a multi-community site (`#fp2-phase-select`, Grandview Yard 2026-12-14) one community's
    SiteId: GetFloorPlans&mppropertyid=<site_id>, GetUnits&siteid=<site_id>. Without params.site_id the site's
    default community is read. Plans with no available unit stay as unpriced "[floorplan]" rows, unless params.plan_from is
    true: then the plan's own printed "From $X" (minimumMarketRent, 220 Water NYU 2026-12-16) is kept as advertised_from."""
    base = re.match(r"(https://[^/]+)", _https(url)).group(1)
    sid = str(params.get("site_id") or "")

    def get(act):
        body = HX.fetch(f"{base}/CmsSiteManager/callback.aspx?act=Proxy/{act}")
        body = re.sub(r"^[\w\$\.]+\(", "", body.strip())
        return json.loads(re.sub(r"\)\s*;?\s*$", "", body))
    fps = get("GetFloorPlans" + (f"&mppropertyid={sid}" if sid else ""))
    plans = {str(p["id"]): p for p in fps.get("floorplans", [])}

    def plan_img(p):
        ims = sorted(p.get("floorPlanImages") or [], key=lambda i: (0 if re.search(r"2D|Diagram", str(i.get("tag")), re.I) else 1,
                                                                    i.get("displaySequence") or 0))
        if not ims:
            return ""
        src = ims[0].get("httpsSrc") or ims[0].get("src") or ""
        return src.replace("%s", f"{ims[0].get('maxWidth') or 700}x{ims[0].get('maxHeight') or 700}") if "%s" in src else src
    try:
        units = get("GetUnits&available=true&honordisplayorder=true" + (f"&siteid={sid}" if sid else "")).get("units", [])
    except Exception:  # noqa: BLE001
        units = []
    rows, covered = [], set()
    for u in units:
        if u.get("displayed") is False or u.get("active") is False or (sid and str(u.get("propertyId")) != sid):
            continue
        rent = u.get("rent")
        val = float(rent) if rent not in (None, "", 0) else ""
        p = plans.get(str(u.get("floorplanId")), {})
        covered.add(str(u.get("floorplanId")))
        rows.append(HX._row(
            unit_or_floorplan_label=f"{p.get('name') or u.get('floorplanName') or 'Floorplan'} — Unit {u.get('unitNumber') or u.get('name', '')}",
            beds=u.get("numberOfBeds", p.get("bedRooms", "")), baths=u.get("numberOfBaths", p.get("bathRooms", "")),
            sqft=u.get("squareFeet", ""), base_rent=val, price_basis="base" if val != "" else "",
            availability=" — ".join(x for x in [u.get("leaseStatus", ""), ("vacant " + str(u.get("vacantDate"))[:10]) if u.get("vacantDate") else ""] if x),
            layout_image_url=plan_img(p), price_status="listed" if val != "" else "not_publicly_listed"))
    for pid, p in plans.items():
        if pid in covered:
            continue
        rent = p.get("rentMin") or p.get("rent")
        val = float(rent) if rent not in (None, "", 0) else ""
        pf = bool(params.get("plan_from")) and val == "" and str(p.get("rentRange") or "").startswith("From") and bool(p.get("minimumMarketRent"))
        if pf:
            val = float(p["minimumMarketRent"])
        rows.append(HX._row(unit_or_floorplan_label=(p.get("name") or "") + " [floorplan]", beds=p.get("bedRooms", ""),
                            baths=p.get("bathRooms", ""), sqft=p.get("squareFeet", "") or p.get("minSquareFeet", ""),
                            base_rent=val, price_basis="advertised_from" if pf else "base" if val != "" else "", availability="no available units listed",
                            layout_image_url=plan_img(p), price_status="listed" if val != "" else "not_publicly_listed"))
    return rows


HX.EXTRACTORS["realpage_cms_site"] = realpage_cms_site


def entrata_bb_cards(url, params):
    """Entrata ProspectPortal 'conventional' plan cards, read from the rendered page (plain HTTP gets the Cloudflare
    403; entrata_pp finds no rows). Ohio State 2026-12-14 (Homestead sites King Avenue, Village West):
        <plan name> / Beds / Baths 1 bd / 1 ba / Rent / [From] / $960/month / [12mo lease] / Deposit / from / $300 /
        Sq. Ft 450 [+] / ... / '2 Available Details' | 'Get Notified Details' | 'Wait List Details'
    Deposits are skipped (the price is the first $ after 'Rent' and before 'Deposit'). Opt-in by config only."""
    from webtext import to_text
    lines = [l.strip() for l in to_text(_rendered(url), keep_links=False, limit=400000).split("\n") if l.strip()]
    BB = re.compile(r"^Beds\s*/\s*Baths\s+(studio|\d+)\s*(?:bd)?\s*/\s*([\d.]+)\s*ba", re.I)
    out, seen = [], set()
    for i, l in enumerate(lines):
        m = BB.match(l)
        if not m:
            continue
        j = i - 1
        while j >= 0 and lines[j].startswith("(img"):
            j -= 1
        name = lines[j] if j >= 0 and len(lines[j]) <= 80 else ""
        price, sqft, avail, in_rent = "", "", "", False
        for w in lines[i + 1:i + 25]:
            if BB.match(w):
                break
            if re.fullmatch(r"Rent", w, re.I):
                in_rent = True
            elif re.match(r"Deposit", w, re.I):
                in_rent = False
            elif in_rent and price == "" and (pm := re.search(r"\$\s?([\d,]{3,6})", w)):
                price = HX._num(pm.group(1))
            elif (sm := re.match(r"Sq\.?\s*Ft\.?\s*([\d,]{3,5})", w, re.I)):
                sqft = sm.group(1).replace(",", "")
            elif re.search(r"Details$", w) and not avail:
                avail = re.sub(r"\s*Details$", "", w).strip()
                break
        if price != "" and price < HX.MIN_PLAUSIBLE_RENT:
            price = ""
        key = (name, price, sqft)
        if not name or key in seen:
            continue
        seen.add(key)
        out.append(HX._row(unit_or_floorplan_label=name, beds="0" if m.group(1).lower() == "studio" else m.group(1),
                           baths=m.group(2), sqft=sqft, base_rent=price, price_basis="base" if price != "" else "",
                           availability=avail, price_status="listed" if price != "" else "not_publicly_listed"))
    return out


HX.EXTRACTORS["entrata_bb_cards"] = entrata_bb_cards


def floorplan_tiles(url, params):
    """Server-rendered '<div class="floorplan-tile" data-name data-beds data-baths data-rent-min data-rent-max
    data-size>' cards (apollostore.blob.core.windows.net sites; Grant Park, Ohio State 2026-12-14). rent-min 0 means
    'Inquire' (no price). Plain HTTP. Opt-in by config only."""
    import html as _h
    h = HX.fetch(url)
    rows, seen = [], set()
    for m in re.finditer(r'<div class="floorplan-tile[^"]*"([^>]*)>', h):
        a = dict(re.findall(r'data-([a-z-]+)="([^"]*)"', m.group(1)))
        name = _h.unescape(a.get("name", "")).strip()
        if not name or name in seen:
            continue
        seen.add(name)
        body = h[m.end():m.end() + 4000]
        av = re.search(r'class="availability">\s*(?:<h4[^>]*>[^<]*</h4>)?\s*([^<]+?)\s*<', body)
        img = re.search(r'<img[^>]+src="([^"]+)"', body)
        lo, hi = HX._num(a.get("rent-min")), HX._num(a.get("rent-max"))
        lo = lo if lo not in ("", 0, 0.0) else ""
        rows.append(HX._row(unit_or_floorplan_label=name, beds="0" if a.get("beds", "").upper() == "S" else a.get("beds", ""), baths=a.get("baths", ""),
                            sqft=a.get("size", ""), base_rent=lo, price_basis="base" if lo != "" else "",
                            availability="; ".join(x for x in [av.group(1).strip() if av else "",
                                                               f"up to ${int(hi)}" if lo != "" and hi not in ("", 0) and hi > lo else ""] if x),
                            layout_image_url=img.group(1) if img else "",
                            price_status="listed" if lo != "" else "not_publicly_listed"))
    return rows


HX.EXTRACTORS["floorplan_tiles"] = floorplan_tiles


def unit_price_lines(url, params):
    """Small landlord pages that list one unit per block with a monthly price line (Ohio State 2026-12-14):
    gasproperties.com ('Available Aug 2027 220 E. Lane Ave. Apt #3L' / '$1,240 /month - 2 Bedrooms, Flat' / ... /
    '821 sq ft 2 Bedrooms 1 Bathroom'; the page's own '... From $1,195 /month' summary is used only when no unit line
    exists) and 7rent.com ('65 Smith Place #4' / '$1,645.00 per month' / 'Deposit: ...' / '1 bedroom'). Lines that
    name a deposit, fee, utility or per-person charge are never a rent. More than params.max_rows (30) price lines
    means a portfolio page: no rows. params.bare_price: a line that is only '$1,250' is a unit price too (Riverwatch
    Tower: 'Unit 224 - Scioto' / '$1,250' / 'Unit 224' / '560 SF 1 Bed 1 Bath'). params.render: read the headless-
    rendered page (site 403s plain HTTP). Plain HTTP by default. Opt-in by config only."""
    from webtext import to_text
    page = _rendered(url) if params.get("render") else HX.fetch(url)
    lines = [l.strip() for l in to_text(page, keep_links=False, limit=400000).split("\n") if l.strip()]
    PRICE = re.compile(r"(?:(from)\s+)?\$\s?([\d,]{3,6})(?:\.\d\d)?\s*(?:/\s*month|per\s+month|/\s*mo\b)"
                       + (r"|^()\$\s?([\d,]{3,6})(?:\.\d\d)?\s*$" if params.get("bare_price") else ""), re.I)
    BEDS = re.compile(r"\b(\d+)\s*bed(?:room)?s?\b|\b(studios?)\b", re.I)
    BATHS = re.compile(r"\b(\d(?:\.\d)?)\s*bath(?:room)?s?\b", re.I)
    SQFT = re.compile(r"\b([\d,]{3,5})\s*(?:sq\.?\s*ft|SF)\b", re.I)
    found = []
    for i, l in enumerate(lines):
        m = PRICE.search(l)
        if not m or re.search(r"deposit|fee\b|fees\b|utilit|per\s+person|/\s*person", l, re.I):
            continue
        head = re.sub(r"^(?:\(img[^)]*\)\s*)+|\bAvailable\s+(?:now|[A-Z][a-z]{2,8}\.?\s+\d{4})\b|\bfrom\s*$", "", l[:m.start()], flags=re.I).strip(" -|,")
        if len(head) >= 4:
            label = head
        else:
            j = i - 1
            while j >= 0 and (lines[j].startswith("(img") or len(lines[j]) < 3 or
                              re.search(r"appointment|schedule|apply|contact|call us|tour", lines[j], re.I)):
                j -= 1
            label = re.sub(r"\bAvailable\s+(?:now|[A-Z][a-z]{2,8}\.?\s+\d{4})\b", "", lines[j], flags=re.I).strip(" -|,") if j >= 0 else ""
        window = [l[m.end():]] + [w for w in lines[i + 1:i + 6] if not PRICE.search(w)]
        beds = baths = sqft = ""
        for w in window:
            if beds == "" and (b := BEDS.search(w)):
                beds = "0" if b.group(2) else b.group(1)
            if baths == "" and (b := BATHS.search(w)):
                baths = b.group(1)
            if sqft == "" and (s := SQFT.search(w)):
                sqft = s.group(1).replace(",", "")
        found.append((bool(m.group(1)), label[:80], HX._num(m.group(2) or (m.group(4) if m.lastindex and m.lastindex >= 4 else "")), beds, baths, sqft))
    if len({(f[1], f[2]) for f in found}) > int(params.get("max_rows", 30)):
        return []
    units = [f for f in found if not f[0]] or found
    rows, seen = [], set()
    for is_from, label, price, beds, baths, sqft in units:
        if not label or (label, price) in seen or price == "" or price < HX.MIN_PLAUSIBLE_RENT:
            continue
        seen.add((label, price))
        rows.append(HX._row(unit_or_floorplan_label=label, beds=beds, baths=baths, sqft=sqft, base_rent=price,
                            price_basis="base", availability="advertised 'from' price" if is_from else "listed unit",
                            price_status="listed"))
    return rows


HX.EXTRACTORS["unit_price_lines"] = unit_price_lines


def ion_wp_rates(url, params):
    """Lark / Ion student WordPress theme (Lark Columbus, Ohio State 2026-12-14; Alight Tempe 2026-12-18). Each plan is
    <div id="floorplan-N" class="floorplan"> with <h2>5 Bedroom<br>5 Bath*</h2> and either <h4 class="rate"> or, when
    the plan has options (Standard / XL), one .fp-option + .fp-option-rates per option. A struck price
    (<del class="rate-strikethrough">) is the old rate: the row takes the special (current) rate and keeps the old one
    in concessions_raw. The DOM ion_wp parser reads only plans with options and takes the struck price. Per bed.
    params.html_files reads a checked-in capture. params.render reads the page after scripts (SiteGround's
    non-interactive check). params.name_from "big_label" uses the short code in .big-label (4B) as the plan name.
    An interactive "complete the captcha" page returns no rows. A page that already has floor-plan cards is
    the rates page: SiteGround's cleared check leaves "sgcaptcha" in tracking-pixel referrers, and that is not a wall."""
    pages = [open(f, errors="replace").read() for f in (params.get("html_files") or []) if os.path.exists(f)]
    if pages:
        h = pages[0]
    elif params.get("render"):
        h = _rendered(url, selector=".floorplan h4.rate, .floorplan .fp-option-rates", wait_ms=25000)
    else:
        h = HX.fetch(url)
    if _bot_challenge(h) and 'id="floorplan-' not in (h or ""):
        return []
    return _ion_wp_rate_rows(h, params)


def _ion_baths(name):
    """'4 Bath' -> '4', '4½ Bath' / '4 1/2 Bath' -> '4.5'. The heading uses U+00BD, not a decimal."""
    m = re.search(r"(\d(?:\.\d+)?)(\s*(?:½|&frac12;|1/2))?\s*Bath", name or "", re.I)
    if not m:
        return ""
    n = float(m.group(1)) + (0.5 if m.group(2) else 0)
    return str(int(n)) if n.is_integer() else f"{n:g}"


def _ion_wp_rate_rows(h, params):
    import html as _h
    clean = lambda s: re.sub(r"\s+", " ", _h.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()

    def rate_of(block):
        # Drop the struck price first. special-rates often wraps <sup>$</sup>605<span class="not-bold">,
        # so a regex that stops at the first </span> would miss the current rate and keep the old one.
        old = re.search(r"<del[^>]*>(.*?)</del>", block, re.S)
        rest = re.sub(r"<del[^>]*>.*?</del>", " ", block, count=1, flags=re.S)
        rest = re.sub(r'<span class="tier-contracts.*', "", rest, flags=re.S)
        return HX._num(clean(rest)), HX._num(clean(old.group(1))) if old else ""
    rows, seen = [], set()
    parts = re.split(r'(?=<div id="floorplan-\d+" class="floorplan[ "])', h or "")
    for part in parts[1:]:
        part = part[:12000]
        nm = re.search(r"<h2>(.*?)</h2>", part, re.S)
        if not nm:
            continue
        name = clean(nm.group(1).replace("<br>", " ").replace("<br/>", " ").replace("<br />", " ")).rstrip("*").strip()
        big = re.search(r'class="big-label"[^>]*>([^<]+)', part)
        shown = clean(big.group(1)) if params.get("name_from") == "big_label" and big and clean(big.group(1)) else name
        bb = re.search(r"(\d+)\s*Bed", name, re.I)
        beds = "0" if re.search(r"studio", name, re.I) else (bb.group(1) if bb else "")
        baths = _ion_baths(name)
        scope = part[part.find("floorplan-images"):] if "floorplan-images" in part else part
        img = re.search(r'<img[^>]+src="([^"]+)"', scope)
        opts = re.findall(r'<div class="fp-option">(.*?)</div>\s*<div class="fp-option-rates">(.*?)</div>\s*</div>', part, re.S)
        status = re.search(r'tier-contracts[^"]*">([^<]*)<', part)
        # class is "rate" or "rate double-line" (struck price stacked under the special). Not "rate-select-title".
        rate_h = re.search(r'<h4 class="rate(?:\s[^"]*)?">(.*?)</h4>', part, re.S)
        items = [(f"{shown} ({clean(o)})", r) for o, r in opts] or [(shown, rate_h.group(1) if rate_h else "")]
        for label, block in items:
            cur, was = rate_of(block)
            st = re.search(r'tier-contracts[^"]*">([^<]*)<', block) or status
            key = (label, beds, baths, cur)
            if key in seen:          # the same list is printed again for the narrow layout
                continue
            seen.add(key)
            rows.append(HX._row(unit_or_floorplan_label=label, beds=beds, baths=baths,
                                base_rent=cur, price_basis="base" if cur != "" else "",
                                concessions_raw=f"was ${int(was)} (struck through on the page)" if was != "" and cur != "" and was > cur else "",
                                concessions_type="other" if was != "" and cur != "" and was > cur else "",
                                availability="; ".join(x for x in [clean(st.group(1)) if st else "", "per bed"] if x),
                                layout_image_url=img.group(1) if img else "",
                                price_status="listed" if cur != "" else "not_publicly_listed"))
    return rows


HX.EXTRACTORS["ion_wp_rates"] = ion_wp_rates


def gogetter_wc_rates(url, params):
    """Gogetter / WooCommerce floorplan cards over plain HTTP.

    Same cards as the DOM backend ``gogetter_wc_floorplans`` (``.floorplan-cards``,
    ``.floorplan-title``, ``.current-price``, ``.fp-card-term-date``). Latitude
    (UIUC, 2026-12-18): SiteGround sends those cards, prices as ``&#36;969``, to
    the shared Chrome UA. ``/wp-json`` answers with an sgcaptcha redirect, and the
    DOM backend needs headless Chrome. The HTML already has the rows, so this
    reader does not open a browser. ``params.html_files`` is a checked-in capture;
    otherwise the live page is fetched. A "Contact us for rate" card stays unpriced.
    """
    import lxml.html
    from urllib.parse import urljoin
    parts = []
    for f in (params or {}).get("html_files") or []:
        try:
            parts.append(open(f, errors="replace").read())
        except OSError:
            pass
    raw = "\n".join(parts) if parts else HX.fetch(url)
    root = lxml.html.fromstring(raw)

    def token(cls):
        return f"contains(concat(' ', normalize-space(@class), ' '), ' {cls} ')"

    def text_of(node, cls):
        hit = node.xpath(f".//*[{token(cls)}]")
        return re.sub(r"\s+", " ", hit[0].text_content()).strip() if hit else ""

    rows, seen = [], set()
    for card in root.xpath(f"//div[{token('floorplan-cards')}]"):
        name = text_of(card, "floorplan-title").rstrip("*").strip()
        if not name or name in seen:
            continue
        seen.add(name)
        beds_t, baths_t = text_of(card, "bed-count"), text_of(card, "bath-count")
        price = text_of(card, "current-price") or text_of(card, "price-section")
        term = text_of(card, "fp-card-term-date")
        imgs = card.xpath(f".//img[{token('floorplan-image')}]") or card.xpath(
            f".//*[{token('floorplan-cards-header')}]//img")
        img = ""
        if imgs:
            img = imgs[0].get("data-src") or ""
            if not img or str(img).startswith("data:"):
                src = imgs[0].get("src") or ""
                img = "" if src.startswith("data:") else src
            if img:
                img = urljoin(url, img)
        blob = f"{beds_t} {baths_t} {name}"
        beds = "0" if re.search(r"studio", blob, re.I) else ""
        mb = re.search(r"(\d+)\s*(?:bed|br|bd|bedroom)", blob, re.I)
        if mb:
            beds = mb.group(1)
        ma = re.search(r"(\d+(?:\.\d+)?)\s*(?:bath|bathroom)", blob, re.I)
        baths = ma.group(1) if ma else ""
        contact = bool(re.search(r"contact us for rate|call for|\bn/?a\b", price or "", re.I))
        rent = "" if contact else HX._num(price)
        if rent != "" and rent < HX.MIN_PLAUSIBLE_RENT:
            rent = ""
        rows.append(HX._row(
            unit_or_floorplan_label=name, beds=beds, baths=baths, base_rent=rent,
            price_basis="base" if rent != "" else "",
            availability="; ".join(x for x in [term, price if contact else ""] if x),
            layout_image_url=img,
            price_status="listed" if rent != "" else "not_publicly_listed"))
    return rows


HX.EXTRACTORS["gogetter_wc_rates"] = gogetter_wc_rates


# Network fingerprint fallback (legacy scripts/fingerprint.js): XHR URL pattern -> adapter
NET_RULES = [
    (r"sightmap\.com/app/api/v1/[a-z0-9]+/sightmaps/\d+", "sightmap", lambda m, u: {"api_url": m.group(0)}),
    (r"doorway-api\.knockrentals\.com/v1/property/(\w+)", "knock_doorway", lambda m, u: {"property_id": m.group(1)}),
    (r"/api/lightning/floorplans/(\d+)", "acc_lightning", lambda m, u: {"list_id": int(m.group(1))}),
    (r"https?://[^/]+/wp-json/theme/entrata/v1/floor-plans", "wp_entrata_json", lambda m, u: {"api_url": m.group(0)}),
    (r"https?://[^/]+/wp-json/gmh-student/floorplans/categories", "wp_entrata_json", lambda m, u: {"api_url": m.group(0)}),
    (r"cmssitemanager/callback\.aspx", "realpage_cms_proxy", lambda m, u: {}),
    (r"inventory\.g5marketingcloud\.com/graphql", "g5_sniff", lambda m, u: {}),
    (r"cgsynergyapi[^/]*/api/community/([^/?#]+)", "cg_synergy", lambda m, u: {"domain": m.group(1)}),
    (r"realpage\.com/.*(floorplan|unit)", "realpage_sniff", lambda m, u: {}),
]


def net_fingerprint(url, out_dir):
    """Open the floor-plans page in a browser, record its JSON/XHR traffic (cached in raw/<slug>/fingerprint.json)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    fp = out_dir / "fingerprint.json"
    if not fp.exists():
        npm_root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
        try:
            subprocess.run(["node", str(Path(__file__).parent / "fingerprint.js"), url, "fingerprint", str(out_dir)],
                           capture_output=True, text=True, timeout=120, env={**os.environ, "NODE_PATH": npm_root, "DOM_PROFILE": PROFILE})
        except subprocess.TimeoutExpired:
            return None
    return json.loads(fp.read_text()) if fp.exists() else None


def net_candidates(fp, page_url):
    out, seen = [], set()
    for n in (fp or {}).get("network", []):
        for rx, backend, prm in NET_RULES:
            m = re.search(rx, n["url"], re.I)
            if m and backend not in seen:
                seen.add(backend)
                out.append({"backend": backend, "url": page_url, "params": prm(m, n["url"]),
                            "why": f"network call {n['url'][:80]}"})
    return out


def _n(v):
    try:
        f = float(str(v).replace(",", "").replace("$", ""))
        return int(f) if f.is_integer() else f
    except (TypeError, ValueError):
        return None


GLUED_CARD = re.compile(r"^(?P<label>.*?)(?P<beds>studio|\d)\s*bed(?:room)?s?,\s*(?P<baths>\d(?:\.\d)?)\s*bath(?:room)?s?"
                        r"(?:,\s*(?P<sqft>[\d,]{3,5})\s*sq\.?\s*ft)?(?P<avail>\d+\s*available)?\s*(?:from)?\s*"
                        r"(?:\$(?P<rent>[\d,]{3,6})\s*/\s*month)?", re.I)


def unglue(r):
    """Entrata card text read as one label (The Halston, 2026-12-03): "A11 Bed, 1 Bath, 868 SqFt2 AvailableFrom
    $1,075/month..." -> label A1, 1 bed, 1 bath, 868 sqft, "2 Available", $1075. Beds are one digit, so the label is
    everything before the digit that starts "N Bed"."""
    m = GLUED_CARD.match(r.get("unit_or_floorplan_label") or "")
    if not m or not m.group("label").strip() or r.get("beds") not in (None, ""):
        return r
    r = dict(r)
    r["unit_or_floorplan_label"] = m.group("label").strip()
    r["beds"] = 0 if m.group("beds").lower() == "studio" else int(m.group("beds"))
    r["baths"] = float(m.group("baths"))
    if m.group("sqft"):
        r["sqft"] = int(m.group("sqft").replace(",", ""))
    if m.group("rent") and not r.get("base_rent"):
        r["base_rent"] = m.group("rent").replace(",", "")
    if m.group("avail"):
        r["availability"] = m.group("avail").strip()
    return r


def _basis_hint(cand, label):
    """Rent basis of one row when the building type gets it wrong. Opt-in by pin: params.basis_unit_match / basis_bed_match
    are regexes on the row label ("(Entire Unit)" rows of a by-the-bed building; "(Private)" rows of an apartment community)."""
    p = cand.get("params") or {}
    for k, v in (("basis_unit_match", "unit"), ("basis_bed_match", "bed")):
        if p.get(k) and re.search(p[k], label or "", re.I):
            return v
    return "unit" if cand["backend"] in UNIT_PRICED else None


def convert(r, cand, basis_fn, btype):
    """Legacy scraper row -> rebuild units row."""
    r = unglue(r)
    label = r.get("unit_or_floorplan_label") or ""
    if label.startswith("{"):
        # SightMap (2026-12) sends floor_plan "name" as {"name": "A1", "provider_id": "..."}; the byte-copied legacy
        # extractor writes that object into the label ('{"name":"A1",...} — APT 1005'). Keep its name, drop the JSON.
        try:
            obj, end = json.JSONDecoder().raw_decode(label)
            if isinstance(obj, dict) and obj.get("name"):
                label = str(obj["name"]) + label[end:]
        except ValueError:
            pass
    avail = r.get("availability") or None
    pmin = _n(r.get("base_rent"))
    if pmin is None:
        # Total-only rows (Entrata "Total Monthly", no base) still count as priced.
        pmin = _n(r.get("total_price_with_mandatory_fees"))
    if pmin is not None and pmin < HX.MIN_PLAUSIBLE_RENT:
        pmin = None
    rng = re.search(r"advertised range \$([\d.]+)-\$([\d.]+)", avail or "")
    total = _n(r.get("total_price_with_mandatory_fees"))
    return {"name": label, "beds": _n(r.get("beds")), "baths": _n(r.get("baths")), "sqft": _n(r.get("sqft")) or (r.get("sqft") or None),
            "price_min": pmin, "price_max": _n(rng.group(2)) if rng else pmin,
            # unpriced: the row's own label if the adapter or pin set one ("Call for pricing": layout_only.plan_gallery,
            # params.unpriced_label); no adapter set price_label before 2026-12-14, so other rows stay None
            "price_label": (f"${pmin}" + (f" (${total} with mandatory fees)" if total and total != pmin else "")) if pmin
            else (r.get("price_label") or None),
            # whole-unit rental portals (AppFolio, Buildium) price the unit, whatever the building type says
            "rent_basis": basis_fn(label + " " + (avail or ""), btype, _basis_hint(cand, label)),
            "availability": avail, "concession": r.get("concessions_raw") or None,
            # legacy schema kept whole (FML_scraper CLAUDE_BUILD.md): base vs total-with-fees, parsed concessions, images
            "base_rent": pmin, "total_price_with_mandatory_fees": total, "price_basis": r.get("price_basis") or None,
            "concessions_type": r.get("concessions_type") or None, "concessions_value": _n(r.get("concessions_value")),
            "price_image_url": r.get("price_image_url") or None, "concessions_image_url": r.get("concessions_image_url") or None,
            "layout_image_url": r.get("layout_image_url") or None, "source_url": r.get("source_url") or cand["url"],
            "source_type": r.get("source_type") or ("locator" if cand.get("source_type") == "locator" or is_locator(cand["url"]) else "first_party_site"),
            "source_notice": r.get("source_notice") or None,      # public brokerage page with a personal-use notice (dawn_realty_rentals, 2026-12-16)
            "adapter": cand["backend"]}


def extract(b, meta, html_by_kind, cfg, basis_fn, log=None):
    """Try every detected adapter. Returns (rows, chosen_backend, tried[]). Keeps the adapter with the most priced
    rows (ties: most rows). Browser parsers stop at the first one that returns rows (each costs ~30 s)."""
    cands = detect(b, meta, html_by_kind, cfg)
    tried, best, got_dom = [], None, False
    rd = cfg["dir"] / "raw" / meta.get("slug", "")
    resc = cfg["dir"] / "rescues" / f"{meta.get('slug', '')}.json"

    def run_list(cands):
        nonlocal best, got_dom
        for cand in cands:
            if is_ils(cand.get("url"), cfg):          # aggregators / campus directories are never a rent source
                tried.append({"backend": cand["backend"], "why": cand["why"], "status": "skipped_ils", "rows": 0, "priced": 0})
                continue
            if is_locator(cand.get("url")) and has_own_site(b, meta):
                # locator policy (Elijah 2026-12-15): a local locator only when the building has no site of its own
                tried.append({"backend": cand["backend"], "why": cand["why"], "status": "skipped_locator_has_own_site", "rows": 0, "priced": 0})
                continue
            is_dom = cand["backend"] in DOM_BACKENDS
            if is_dom and (got_dom or (best and best[0][0] > 0)):
                continue
            raw, status = _run(cand)
            raw = [r for r in raw if _keep_discovered_row(r)]
            rows = [convert(r, cand, basis_fn, b["building_type"]) for r in raw]
            tried.append({"backend": cand["backend"], "why": cand["why"], "status": status, "rows": len(rows),
                          "priced": sum(1 for r in rows if r["price_min"])})
            if rows:
                got_dom = got_dom or is_dom
                score = (sum(1 for r in rows if r["price_min"]), len(rows))
                if best is None or score > best[0]:
                    best = (score, rows, cand["backend"], cand)

    run_list(cands)
    fpu = meta.get("pages", {}).get("floorplans") or meta.get("pages", {}).get("home")
    if not best and fpu and meta.get("slug"):
        # no marker matched: watch the page's network traffic for a known feed (legacy fingerprint.js)
        run_list(net_candidates(net_fingerprint(fpu, rd), fpu))
    if meta.get("slug") and (not best or best[0][0] == 0):
        # last deterministic step: printed plan lines on the saved pages (replaces most LLM page reads)
        before = best
        files = [repo_rel(rd / f"{k}.html") for k in ("floorplans", "floorplans2", "fpdetail", "home")]
        run_list([{"backend": "text_plan_list", "url": fpu or "", "params": {"html_files": files}, "why": "plan lines in page text"}])
        if before and best and best[3]["backend"] == "text_plan_list" and best[0][0] <= before[0][0]:
            best = before
    if resc.exists():               # local file, free: let it compete on priced rows with whatever the live run got
        run_list([{"backend": "headed_rescue", "url": json.loads(resc.read_text()).get("source_url") or fpu or "",
                   "params": {"file": repo_rel(resc)}, "why": "hand-saved rescue file"}])
    # postmortem 2026-12-14 fixes 2, 1, 3: one hop, then the range fallback, then no_public_pricing evidence
    best = post_fallbacks(b, meta, html_by_kind, cfg, basis_fn, best, tried)
    if log:
        log(b["canonical_name"], tried)
    return (best[1], best[2], tried, best[3]) if best else ([], None, tried, None)


def has_own_site(b, meta=None):
    """The building has a site that is not a locator (own domain, manager page, portal): locator sources are skipped."""
    urls = [b.get("website"), (meta or {}).get("seed")] + list(((meta or {}).get("pages") or {}).values())
    return any(u and not is_locator(u) and not is_ils(u) for u in urls)


_UNFREEZABLE = ("text_plan_list", "headed_rescue", "llm_page_read", "range_fallback")


def post_fallbacks(b, meta, html_by_kind, cfg, basis_fn, best, tried):
    """Runs after every adapter in extract(), like attach_images, when no adapter gave a priced row:
      2. one hop (price_fallback.hop): portal hosts routed to their backends, Apply / Availability / Floor plans /
         Lease pages through the same detect(), brochure / rate PDFs; at most price_fallback.HOP_MAX, never is_ils or a
         locator. The winner is frozen like any adapter (write_listing_config); refresh keeps reading it.
      1. range fallback (price_fallback.rows_from_texts) over the saved home / floor-plans pages plus the hop pages:
         advertised_range / advertised_from rows per bed type. Frozen as backend `range_fallback` (live pages at
         refresh), with the adapter that found unpriced plans as params.base.
      3. evidence: still unpriced -> a tried[] entry `no_public_pricing_check` with {quote, url, checked_at,
         portal_links, valid} (enrich_listings stores it in listings.json)."""
    import price_fallback as PF
    if not meta.get("slug") or (best and best[0][0] > 0):
        return best
    h = PF.hop(b, meta, html_by_kind, cfg, detect, DOM_BACKENDS)
    for cand in h["cands"]:
        if is_ils(cand.get("url"), cfg) or is_locator(cand.get("url")):
            continue
        raw, status = _run(cand)
        raw = [r for r in raw if _keep_discovered_row(r)]
        rows = [convert(r, cand, basis_fn, b["building_type"]) for r in raw]
        tried.append({"backend": cand["backend"], "why": cand["why"], "status": status, "rows": len(rows),
                      "priced": sum(1 for r in rows if r["price_min"]), "hop_url": cand["url"]})
        if rows:
            score = (sum(1 for r in rows if r["price_min"]), len(rows))
            if best is None or score > best[0]:
                best = (score, rows, cand["backend"], cand)
    if not best or best[0][0] == 0:
        texts = PF.saved_texts(html_by_kind, meta) + h["texts"]
        raw = PF.rows_from_texts(texts)
        if raw:
            hit_urls = [u for t, u in texts if u and PF.scan_text(t)]
            pdfs = [u for u in hit_urls if u in h["pdf_urls"]]
            pages_meta = meta.get("pages") or {}
            url0 = pages_meta.get("home") or meta.get("seed") or b.get("website") or (hit_urls[0] if hit_urls else "")
            params = {"urls": [u for u in dict.fromkeys(hit_urls) if u not in pdfs] or [url0]}
            if pdfs:
                params["pdf_urls"] = pdfs
            base = best[3] if best else None
            if base and base["backend"] not in _UNFREEZABLE and not (base.get("params") or {}).get("html_files"):
                params["base"] = {k: base[k] for k in ("backend", "url", "params")}
            cand = {"backend": "range_fallback", "url": url0, "params": params,
                    "why": "range fallback: stated rent on the building's own pages" + (" (after a hop)" if set(hit_urls) - {u for _t, u in PF.saved_texts(html_by_kind, meta)} else "")}
            conv = [convert(r, cand, basis_fn, b["building_type"]) for r in raw]
            keep = [r for r in (best[1] if best else []) if not str(r.get("name") or "").startswith("(")]
            rows = keep + conv
            tried.append({"backend": "range_fallback", "why": cand["why"], "status": "ok", "rows": len(conv),
                          "priced": sum(1 for r in conv if r["price_min"])})
            best = ((sum(1 for r in rows if r["price_min"]), len(rows)), rows, "range_fallback", cand)
    if not best or best[0][0] == 0:
        ev = PF.evidence(PF.saved_texts(html_by_kind, meta), h["portal_links"])
        tried.append({"backend": "no_public_pricing_check", "why": ev["why"], "status": "valid" if ev["valid"] else "unverified",
                      "rows": 0, "priced": 0, "evidence": {k: ev[k] for k in ("quote", "url", "checked_at", "portal_links", "valid")},
                      "hop_visited": h["visited"]})
    return best


def sister_feed(b, basis_fn):
    """Second pass for buildings with no site of their own in the roster (seed = a directory page): a multi-building
    ACC feed found through a sister building may carry this building as one of its LocationFilters."""
    names = [b["canonical_name"]] + list(b.get("aliases") or [])
    for list_id in list(_acc_cache):
        # the building's name must carry the community's own name too ("The Block" + "Leon"). Matching on the
        # location word alone gave Texan Tower Condos another community's "Texan" plans.
        title = _toks(_acc_cache[list_id].get("Title")) - {"the", "at", "on", "of"}
        names_ok = [n for n in names if title and title <= _toks(n)]
        if not names_ok:
            continue
        loc, locs = acc_pick_location(list_id, names_ok)
        if loc and loc != "NO_MATCH":
            cand = {"backend": "acc_lightning", "url": f"https://www.americancampus.com/api/lightning/floorplans/{list_id}",
                    "params": {"list_id": list_id, "location_filter": loc}, "why": f"sister feed {loc}"}
            raw, status = _run(cand)
            rows = [convert(r, cand, basis_fn, b["building_type"]) for r in raw]
            if rows:
                return rows, {"cand": {k: cand[k] for k in ("backend", "url", "params")}, "backend": "acc_lightning", "why": cand["why"], "status": status, "rows": len(rows),
                              "priced": sum(1 for r in rows if r["price_min"])}
    return [], None


def feed_platforms(html_by_kind):
    low = "\n".join(html_by_kind.values()).lower()
    return [n for n, rx in FEED_MARKERS if re.search(rx, low)]


def coverage_flags(rows, adapter, html_by_kind, text_blob, tried=None):
    """Cheap undercount checks, written to listings.json and surfaced in the QC report."""
    flags = []
    fp = [p for p in feed_platforms(html_by_kind) if p != "appfolio" or "appfolio.com" in "\n".join(html_by_kind.values()).lower()]
    if fp and not adapter:
        flags.append("feed_platform_but_no_adapter_rows:" + ",".join(fp))
    if tried is not None and any(t.get("status") == "blocked_bot_wall" for t in tried) and adapter in (None, "llm_page_read"):
        # Cloudflare stops headless Chromium. Legacy fix: open the URL in a real (headed) browser and save the
        # floor-plan JSON, then ingest it (FML_scraper ingest_headed_rescues.py). Listed in the QC report.
        flags.append("blocked_bot_wall_needs_headed_browser:" + ",".join(t["backend"] for t in tried if t.get("status") == "blocked_bot_wall"))
    prices = {m for m in re.findall(r"\$\s?(\d{1,2},?\d{3}|\d{3})\b", text_blob or "")}
    if len(prices) > 2 * len(rows) + 4:
        flags.append(f"page_shows_{len(prices)}_distinct_prices_vs_{len(rows)}_rows")
    if adapter and rows and not any(r["price_min"] for r in rows) and prices:
        flags.append("adapter_rows_unpriced_but_page_shows_prices")
    return flags


# More opt-in backends (Ohio State 2026-12-14, new names only): entrata_fp_cards, thrive_unit_cards, rentpress_json,
# g5_graphql_floorplans, data_plan_cards, rentcafe_fp_detail, jsonld_floorplan_offers, name_stack_cards
import listing_adapters_extra  # noqa: E402,F401  (registers into HX.EXTRACTORS)
# Layout-only reader (2026-12-14, new name only): plan_gallery, plans published without prices -> "Call for pricing"
import layout_only  # noqa: E402,F401  (registers into HX.EXTRACTORS)
# Postmortem fixes (2026-12-15, new name only): range_fallback (stated rent on the building's own pages, live)
import price_fallback  # noqa: E402,F401  (registers into HX.EXTRACTORS)
