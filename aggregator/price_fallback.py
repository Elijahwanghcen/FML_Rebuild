"""Postmortem 2026-12-14 fixes (docs/POSTMORTEM_PRICING_2026-12-14.md, "System updates recommended"):

  1. range fallback   a building whose adapters gave 0 priced rows: read a stated rent off its own home / floor-plans
                      pages ("Rent $925 - $1125", "Studios as low as $899", "starting at $665/month", "$849 per room").
                      Rows are labelled advertised_range / advertised_from, one per bed type when the text names one.
  2. one hop          the building's own pages link the price one click away: a leasing portal (SecureCafe, ResMan,
                      SightMap, RealPage OLL, MRI ProspectConnect, AppFolio, Razz, Entrata portal path ...), an
                      Apply / Availability / Floor plans / Lease page, or a brochure / rate PDF. Known portal hosts are
                      routed to the existing backends; other pages go through the same detect(). At most HOP_MAX pages,
                      never a listing site (is_ils) or a locator.
  3. evidence         `no_public_pricing` is valid only with a quoted phrase ("Call for pricing") from the home or
                      floor-plans page AND no portal link. evidence() returns {quote, url, checked_at} or why not.
  7. layout QC        layout_qc(): "page shows N plan images but rows have no plan names", "named plans on the page,
                      0 rows". Report only.

Build (enrich_listings -> listing_adapters.extract) uses the saved pages; the winner is frozen as a live config
(`range_fallback` backend below, or the hop's backend). Refresh (refresh_listings) runs the range fallback on live pages
for UNLOCKED pins with no priced row only; a locked pin needs params.range_fallback (opt-in), so a locked layout-only
pin ("Call for pricing") never grows a price on its own.
"""
import html as _html
import json
import re
import sys
import time
from urllib.parse import urljoin, urlparse

from common import ROOT
sys.path.insert(0, str(ROOT / "reference" / "legacy_ut_scraper" / "extractors"))
import http_extractors as HX  # noqa: E402  (listing_adapters sets HX.UA; import it before fetching)

MIN_RENT, MAX_RENT = 300, 6000          # per-bed student sites stay above 300; sale prices and annual figures above 6000
HOP_MAX = 6                             # hop pages (or portal routes) per building
SEG_MAX = 160                           # text looked at before a figure (cut at the previous figure)

# ---------------------------------------------------------------------------------------------------------------------
# 1. Range fallback: scan page text for a stated rent
# ---------------------------------------------------------------------------------------------------------------------
_N = r"(?:\d{1,2},\d{3}|\d{3,4})(?:\.\d\d)?(?!\d|,\d)"
FIG = re.compile(r"\$\s?(?P<lo>" + _N + r")\s*(?:\*+|\+)?"
                 r"(?:\s*(?:per month|a month|/\s*mo(?:nth)?\.?))?"
                 r"(?:\s*(?:-|–|—|to)\s*\$?\s?(?P<hi>" + _N + r"))?")
# words right before the figure that make it a rent
TRIG_BEFORE = re.compile(
    r"(?:starting (?:at|from)|starts? (?:at|from)|\bfrom(?: only| just)?|as low as|as little as|"
    r"rates? (?:of|from|starting(?: at)?|as low as|begin(?:ning)? at)|\brents?\b|\brental rates?|\brates?\b|"
    r"\bprices? (?:from|starting(?: at)?|range)|\bpricing\b|range[sd]? (?:from|between)|\bmonthly(?: rent| payments?)?|"
    r"per month|/\s*mo|rent range|price range)"
    r"(?:\s+(?:around|about|approximately|approx\.?|just|only))?\s*[:\-|]?\s*$", re.I)
# a bed type right before the figure, with only bath / size facts between ("B1 2 Bed | 2 Bath | 950 Sq. Ft. $1,299",
# "One Bedroom - $740"); a place name in between ("2 beds, 1 bath Hyde Park $475" on a list of buildings) does not count
BED_NEAR = re.compile(r"(?:studio|efficiency|\b(?:\d|one|two|three|four|five)\s*-?\s*(?:bed(?:room)?s?|br|bd)\b)"
                      r"(?:[\s,|/•·:–-]+(?:\d+(?:\.\d)?\s*(?:bath(?:room)?s?|ba)\b|[\d,]+\s*(?:sq\.?\s*ft\.?|sqft|sf|square f(?:ee|oo)t)))*"
                      r"[\s,|/•·:–-]*$", re.I)
TRIG_AFTER = re.compile(r"^\s*(?:\*+\s*)?(?:/\s*(?:mo|month|rm|room|bed|bd|person|student)\b|per (?:month|room|bed(?:room|space)?|"
                        r"person|student)|a month|monthly|/mo\.|mo\.)", re.I)
# a figure whose own clause says one of these is not a rent
GUARD_BEFORE = re.compile(
    r"deposit|\bfees?\b|application|\bapp\b|admin|\bpets?\b|parking|garage|carport|storage|\bsave\b|saving|\boff\b|discount|"
    r"waive|credit|gift|bonus|reward|referr|rebate|\bearn|income|salary|utilit|internet|cable|trash|valet|insurance|"
    r"\blate\b|\bhoa\b|dues|assessment|mortgage|\btax|\bsale\b|for sale|\bsold\b|list(?:ed|ing)? price|purchase|"
    r"down payment|\bup to\b|valued|\bworth\b|package|premium|short[- ]term|\bmeal|tuition|semester|per night|nightly|"
    r"weekly|per week|reserv|holding|amenity fee|months? free|free rent|look (?:&|and) lease|move[- ]?in|special|"
    r"concession|price drop|reduced|\bwas\b|originally|\baverage|\bavg\b|median|\bbudget|\bcost of|\bprize|\bwin\b|"
    r"\bsurcharge|\bpremium|\bper (?:sq|square)|/\s*sq", re.I)
# words right after the figure that bind to it ("$500 deposit", "$300 off"); a following field label with its own figure
# ("Rent $925 - $1125 Deposit $500") does not count against the rent
GUARD_AFTER = re.compile(r"^\s*(?:\*+\s*)?(?:off\b|discount|credit|savings?|gift|bonus|rebate|back\b|"
                         r"(?:deposit|fees?|application|admin(?:istration)?|move[- ]?in)\b(?!\s*(?:fee\s*)?:?\s*\$)|"
                         r"toward|in savings|value|cash|reward|per night|/\s*night|nightly|per week|/\s*wk|/\s*week|"
                         r"per semester|/\s*semester|per term|per year|/\s*yr|annual|sq\.? ?ft|/\s*sq|per square|down\b|"
                         r"sale|visa|amazon)", re.I)
# a figure in a resident's review or in a cross-sell block for other properties
REVIEW = re.compile(r"\b(?:i|i'm|i've|my|me)\b|\bpaid\b|\breview|testimonial|★|☆|“|”", re.I)
CROSS_SELL = re.compile(r"other communities|our other|sister (?:property|communit)|nearby (?:communities|properties)|"
                        r"you (?:may|might) also like|similar (?:communities|properties|listings)|explore more communities|"
                        r"arrow keys to navigate|slide image", re.I)
CLAUSE_BREAK = re.compile(r"[.!?;•|*\n]|\s{3,}|\)\s")
# a page listing several street addresses is a manager's / realtor's multi-listing page: its figures belong to other
# buildings (hometeamproperties.net/unit-listings, quartersoncampus.com/apartments/, a vacancies page)
ADDR = re.compile(r"\b\d{2,5}\s+(?:[NSEW]\.?\s+)?(?:[A-Z0-9][A-Za-z0-9]+\.?\s+){1,3}(?:St|Street|Ave|Avenue|Rd|Road|Dr|Drive|"
                  r"Blvd|Boulevard|Ln|Lane|Way|Ct|Court|Pl|Place|Pkwy|Parkway|Cir|Circle|Trl|Trail|Ter|Terrace|Hwy)\b\.?")
MULTI_ADDR = 3
# a figure under an old leasing season ("Pre-Leasing 2019 - 2020 Availability: Unit #202 ... $1,695")
SEASON = re.compile(r"(?:pre-?leasing|leasing for|now leasing|fall|spring|summer|academic year|school year|lease year)\s*(?:20)?(\d\d)\b", re.I)
# "$500 Starting at $1,299": the first figure is something else (a deposit or a special) when a rent figure follows it
NEXT_RENT = re.compile(r"^\s*(?:\*+\s*)?(?:starting (?:at|from)|from|as low as|rent|rates?)\b[^$]{0,15}\$", re.I)
_W2N = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
BED = re.compile(r"\b(?:(?P<st>studios?|efficienc(?:y|ies))|(?P<a>\d|one|two|three|four|five|six)"
                 r"(?:\s*(?:&|and|or|-|–|/|,)\s*(?P<b>\d|one|two|three|four|five))?\s*[- ]?(?:bed(?:room)?s?|br|bd|bdrm)\b)",
                 re.I)


def _int(s):
    return int(float(s.replace(",", "")))


def _bed_val(s):
    s = s.lower()
    return _W2N.get(s, None) if not s.isdigit() else int(s)


def _beds_in(seg):
    """Bed types the figure belongs to. The bed mention closest to the figure wins when a bath fact follows it (a plan
    card: "A • 1 Bedroom • 1 Bathroom • 434 sqft • $660", after a "1 BR 2 BR 3 BR" filter bar); otherwise every bed
    mention in the segment counts ("1 & 2 bedroom flat apartments starting at", tabs "1 Bedroom ... 2 Bedroom ... Rent")."""
    ms = list(BED.finditer(seg))
    if ms and re.search(r"\d(?:\.\d)?\s*-?\s*(?:bath(?:room)?s?|ba)\b", seg[ms[-1].end():], re.I):
        ms = ms[-1:]
    out = set()
    for m in ms:
        if m.group("st"):
            out.add(0)
            continue
        a = _bed_val(m.group("a"))
        if a is None:
            continue
        out.add(a)
        if m.group("b"):
            b = _bed_val(m.group("b"))
            if b is not None:
                out.update(range(min(a, b), max(a, b) + 1))
    return out


def scan_text(text):
    """Stated rents in one page's text (whitespace collapsed). Returns hits {lo, hi, beds (set), quote}. A hit needs a
    rent word right before the figure ("Rent", "starting at", "as low as", "rates of"), a bed word close before it, or
    "/mo", "per month", "per room" right after it; and none of the guard words in its own clause."""
    hits, prev_end = [], 0
    if len({re.sub(r"\s+", " ", a.group(0)).lower() for a in ADDR.finditer(text)}) >= MULTI_ADDR:
        return []
    this_year = int(time.strftime("%y"))
    for m in FIG.finditer(text):
        lo, hi = _int(m.group("lo")), (_int(m.group("hi")) if m.group("hi") else None)
        seg = text[max(prev_end, m.start() - SEG_MAX):m.start()]
        prev_end = m.end()
        if not (MIN_RENT <= lo <= MAX_RENT) or (hi is not None and not (lo < hi <= MAX_RENT)):
            continue
        if hi is not None and hi > 3 * lo:
            continue                        # "$500 - $2,000" is not one rent range
        brk = [b.end() for b in CLAUSE_BREAK.finditer(seg)]
        clause = seg[brk[-1]:] if brk else seg
        clause = clause[-60:]
        after = text[m.end():m.end() + 40]
        if GUARD_BEFORE.search(clause) or GUARD_AFTER.search(after):
            continue
        if REVIEW.search(clause) or CROSS_SELL.search(text[max(0, m.start() - 300):m.start()]) or NEXT_RENT.search(after):
            continue
        if any(int(y.group(1)) < this_year - 1 for y in SEASON.finditer(seg[-120:])):
            continue
        near = seg[-45:]
        if not (TRIG_BEFORE.search(clause) or TRIG_AFTER.search(after) or BED_NEAR.search(near)):
            continue
        quote = " ".join(text[max(0, m.start() - 70):m.end() + 25].split())
        hits.append({"lo": lo, "hi": hi, "beds": _beds_in(seg[-SEG_MAX:]), "quote": quote,
                     "per_room": bool(re.search(r"per (?:room|bed|person)|/\s*(?:rm|room|bed|person)\b", after + clause, re.I))})
    return hits


def _bed_label(beds):
    if not beds:
        return "Property-wide", ""
    if len(beds) == 1:
        b = next(iter(beds))
        return ("Studio" if b == 0 else f"{b} Bedroom"), str(b)
    lo, hi = min(beds), max(beds)
    return f"{'Studio' if lo == 0 else lo}-{hi} Bedroom", ""


def rows_from_texts(pages, note=""):
    """pages: [(text, url)] -> legacy rows (HX._row), one per bed type (or one property-wide row when no bed type is
    named). A group with an explicit range is advertised_range (lo = lowest low, hi = highest high); otherwise
    advertised_from at the lowest figure."""
    groups = {}
    for text, url in pages:
        for h in scan_text(text or ""):
            key = tuple(sorted(h["beds"]))
            g = groups.setdefault(key, {"lo": None, "hi": None, "range": False, "quotes": [], "url": url, "per_room": False})
            g["lo"] = h["lo"] if g["lo"] is None else min(g["lo"], h["lo"])
            top = h["hi"] or h["lo"]
            g["hi"] = top if g["hi"] is None else max(g["hi"], top)
            g["range"] = g["range"] or h["hi"] is not None
            g["per_room"] = g["per_room"] or h["per_room"]
            if h["quote"] not in g["quotes"]:
                # the quote shown is the one with the group's lowest figure
                (g["quotes"].insert(0, h["quote"]) if h["lo"] == g["lo"] else g["quotes"].append(h["quote"]))
    if any(k for k in groups) and () in groups:
        groups.pop(())                      # a property-wide figure next to per-bed-type figures adds nothing
    rows = []
    for key, g in sorted(groups.items(), key=lambda kv: (len(kv[0]) != 1, kv[0])):
        label, beds = _bed_label(set(key))
        rng = g["range"] and g["hi"] > g["lo"]
        basis = "advertised_range" if rng else "advertised_from"
        head = f"advertised range ${g['lo']}-${g['hi']}" if rng else f"advertised from ${g['lo']}"
        q = g["quotes"][0][:160]
        rows.append(HX._row(unit_or_floorplan_label=f"{label} ({'advertised range' if rng else 'advertised from'})",
                            beds=beds, base_rent=g["lo"], price_basis=basis,
                            availability="; ".join(x for x in [head, "per bed (page says per room / bed)" if g["per_room"] else "",
                                                               f"page states \"{q}\"", f"range fallback, {g['url']}", note] if x),
                            price_status="listed"))
    return rows


def page_text(h):
    from webtext import to_text
    return " ".join(to_text(h or "", keep_links=False, limit=400000).split())


SCAN_KINDS = ("home", "floorplans", "floorplans2", "fpdetail")


def saved_texts(html_by_kind, meta):
    pages = (meta or {}).get("pages") or {}
    return [(page_text(html_by_kind[k]), pages.get(k) or "") for k in SCAN_KINDS if html_by_kind.get(k)]


def _live_html(u):
    """Plain HTTP, the rendered page when the fetch fails or looks blocked / empty (403 walls: Grandes Cortes)."""
    from webtext import BLOCK
    try:
        h = HX.fetch(u)
    except Exception:
        h = ""
    if not h or BLOCK.search(h[:3000]) or len(page_text(h)) < 300:
        import listing_adapters as LA
        h = LA._rendered(u) or h
    return h or ""


def _pdf_page_text(u):
    import listing_adapters_extra as LX
    return " ".join(LX._pdf_text(u).split())


def range_fallback(url, params):
    """Live backend frozen by the build when the range fallback won (registered as HX.EXTRACTORS['range_fallback']).
    params.base  {backend, url, params}: the building's own adapter; its priced rows win, its unpriced plan rows are
                 kept next to the range rows (layouts + a stated rent)
    params.urls  pages to scan (default [url]); params.pdf_urls  PDFs to scan (text layer, OCR fallback)"""
    import listing_adapters as LA
    base_rows = []
    if params.get("base"):
        spec = params["base"]
        base_rows, _st = LA._run({"backend": spec["backend"], "url": spec.get("url") or url, "params": spec.get("params") or {}})
        if any(HX._num(r.get("base_rent")) not in ("", None) or HX._num(r.get("total_price_with_mandatory_fees")) not in ("", None)
               for r in base_rows):
            return base_rows
    pages = []
    for u in params.get("urls") or [url]:
        try:
            pages.append((page_text(_live_html(u)), u))
        except Exception:
            continue
    for u in params.get("pdf_urls") or []:
        try:
            pages.append((_pdf_page_text(u), u))
        except Exception:
            continue
    rows = rows_from_texts(pages, params.get("note") or "")
    keep = [r for r in base_rows if not (r.get("unit_or_floorplan_label") or "").startswith("(")]
    return keep + rows if rows else base_rows


HX.EXTRACTORS.setdefault("range_fallback", range_fallback)


def refresh_fallback(p, raw, cfg):
    """Refresh-time range fallback on live pages for a pin whose rows have no price. Caller decides eligibility
    (unlocked, or locked with params.range_fallback). Pages: the pin's url plus the saved home / floor-plans URLs from
    the build's meta.json (live fetch, no crawling). Returns the new rows ([] when nothing stated)."""
    urls = [p.get("url")]
    mp = cfg["dir"] / "raw" / p["objectID"] / "meta.json"
    if mp.exists():
        pages = json.loads(mp.read_text()).get("pages") or {}
        urls += [pages.get(k) for k in ("home", "floorplans")]
    extra = (p.get("params") or {}).get("range_fallback")
    if isinstance(extra, list):
        urls = extra + urls
    urls = [u for u in dict.fromkeys(u for u in urls if u) if not _blocked(u, cfg)][:3]
    pages = []
    for u in urls:
        try:
            pages.append((page_text(_live_html(u)), u))
        except Exception:
            continue
    return rows_from_texts(pages, "refresh range fallback (live page)")


# ---------------------------------------------------------------------------------------------------------------------
# 2. One hop: Apply / Availability / Floor plans / brochure links and known leasing-portal hosts
# ---------------------------------------------------------------------------------------------------------------------
PORTAL_HOST = re.compile(
    r"securecafe\.com|rentcafe\.com|myresman\.com|entrata\.com|prospectportal\.com|appfolio\.com|sightmap\.com|"
    r"oll-leasing\.|onlineleasing\.realpage\.com|loftliving\.com|myrazz\.site|mriprospectconnect\.com|tenantcloud\.com|"
    r"propertyware\.com|knockrentals\.com|knck\.io|rentmanager\.com|managebuilding\.com|buildium\.com", re.I)
# portal pages that are a login, a payment or a company page, never a price list
NOT_LEASING = re.compile(r"resident(?:services|portal)?|userlogin|sign_?in|/signin|log_?in\b|/login|/pay\b|payment|maintenance|"
                         r"connect/users|account\.appfolio|openid|/terms|privacy|help\.|careers|/Messaging/|TextFromMarketing|"
                         r"^https?://(?:www\.)?(?:appfolio|buildium|rentmanager|entrata|realpage|knockrentals|myrazz|"
                         r"sightmap|tenantcloud|propertyware|rentcafe)\.com", re.I)
HOP_TEXT = re.compile(r"\bapply\b|availab|see (?:all )?units|view units|available units|floor ?plans?|pricing|\brates\b|"
                      r"\blease\b|leasing|brochure|price list|\brentals?\b|\bmodels\b|\bunits\b", re.I)
HOP_PATH = re.compile(r"floor-?plans?|availab|pricing|/rates|/lease|/units|/models|brochure|/rentals", re.I)
# never open an application, sign-in or contact form (Elijah, 2026-12-15): prospectportal application_authentication,
# "Apply" pages, guest cards, tour schedulers, resident portals
FORM_URL = re.compile(r"application|apply/start|/apply(?:[-_/?#.]|$)|apply-?now|applynow|log[-_]?in|sign[-_]?in|signin|sign[-_]?up|"
                      r"register|guest[-_]?card|contact|schedule[-_]?(?:a[-_]?)?tour|book[-_]?(?:a[-_]?)?tour|/tour(?:s)?(?:[/?#]|$)|"
                      r"resident|/portal(?:[/?#]|$)|authenticat|/account", re.I)
# floor-plan / availability / pricing paths, portal floor-plan modules included (prospectportal property_info,
# securecafe floorplans.aspx); these go first, an "Apply" link only when its URL is one of these
FP_PATH = re.compile(r"floor-?plans?|floorplans\.aspx|property_info|availab|pricing|/rates|/units|/models|/lease(?:[/?#]|$)|"
                     r"/rentals|/Search/Index|/oll/|sightmap\.com/(?:app|embed)", re.I)
APPLY_ONLY = re.compile(r"^\W*apply(?: now| online| today| here)?\W*$", re.I)
PDF_TEXT = re.compile(r"brochure|pricing|price|rates?\b|rent|floor ?plans?|application|package|availab|specials?", re.I)
SKIP_HOST = re.compile(r"facebook|instagram|twitter|x\.com|tiktok|youtube|vimeo|linkedin|pinterest|google|yelp|"
                       r"googletagmanager|doubleclick|apple\.com|bing\.com|equalhousing|hud\.gov|ada\.gov|wa\.me|matterport|"
                       r"virtualtours?|tourbuilder|youvisit|engrain|realync", re.I)
ASSET = re.compile(r"\.(?:jpe?g|png|gif|webp|svg|css|js|ico|mp4|mov|zip|docx?|xlsx?)(?:$|[?#])", re.I)
RAZZ_PATTERN = (r"(?P<beds>\d) Beds? \| (?P<baths>\d(?:\.\d)?) Baths? Unit (?P<name>\w+) - [^$]{0,80}? Rent \$(?P<price>[\d,]+) "
                r"Term \d+ Months Sq\. Ft\. (?P<sqft>[\d,]+)")


def _blocked(u, cfg=None):
    from common import is_ils, is_locator
    return is_ils(u, cfg) or is_locator(u)


def _raw_links(h, base):
    """(url, text, kind) for every <a href> and <iframe src> on the page, any host."""
    out = []
    for m in re.finditer(r"(?is)<a\b[^>]*?href\s*=\s*[\"']([^\"'#]+)[\"'][^>]*>(.*?)</a>|<iframe\b[^>]*?\ssrc\s*=\s*[\"']([^\"']+)[\"']", h or ""):
        raw = _html.unescape((m.group(1) or m.group(3) or "").strip())
        if not raw or raw.startswith(("mailto:", "tel:", "javascript:", "sms:")) or "${" in raw or "{{" in raw:
            continue
        try:
            u = urljoin(base, raw)
        except ValueError:
            continue
        if not u.startswith("http"):
            continue
        t = " ".join(_html.unescape(re.sub(r"<[^>]+>", " ", m.group(2) or "")).split()) if m.group(1) else "(iframe)"
        alt = re.search(r"""(?:alt|aria-label|title)\s*=\s*["']([^"']+)""", m.group(0) or "", re.I)
        out.append((u, (t or (alt.group(1) if alt else ""))[:80], "iframe" if m.group(3) else "a"))
    return out


def route(u, b=None):
    """A link to a known leasing portal -> the existing backend for it, or None. Works from Apply / login-flavoured
    links too: the property's listing page is derived from the URL (SecureCafe slug, AppFolio subdomain, MRI id)."""
    from listing_adapters import _street_key
    names = [b["canonical_name"]] + list(b.get("aliases") or []) if b else []
    m = re.search(r"https?://([\w-]+)\.(securecafe|rentcafe)\.com/onlineleasing/([\w-]+)/", u, re.I)
    if m:
        return {"backend": "rentcafe_fp_detail", "url": f"https://{m.group(1)}.{m.group(2)}.com/onlineleasing/{m.group(3)}/floorplans.aspx",
                "params": {}}
    m = re.search(r"https?://([\w-]+)\.myresman\.com/Portal/Applicants/Availability\?[^\s\"'<>]+", u, re.I)
    if m:
        return {"backend": "resman_portal", "url": m.group(0), "params": {}}
    m = re.search(r"https?://([\w-]+)\.mriprospectconnect\.com/(?:Search/Index/)?(\d+)", u, re.I)
    if m:
        return {"backend": "mri_prospectconnect", "url": f"https://{m.group(1)}.mriprospectconnect.com/Search/Index/{m.group(2)}",
                "params": {}}
    m = re.search(r"https?://oll-leasing\.[\w.-]+/oll/\?siteId=\d+", u, re.I)
    if m:
        return {"backend": "realpage_oll", "url": m.group(0) + "#!/oll/search-floorplan", "params": {}}
    m = re.search(r"https?://([\w-]+)\.myrazz\.site", u, re.I)
    if m:
        return {"backend": "text_rows", "url": f"https://{m.group(1)}.myrazz.site/models",
                "params": {"fetch": "render", "price_basis": "listed_unit", "patterns": [{"pattern": RAZZ_PATTERN, "label": "#{name}"}],
                           "note": "Razz leasing site; each plan card shows one open unit"}}
    m = re.search(r"https?://((?!www\.|images\.|cdn\.|passport\.|help\.|account\.)[\w-]+)\.appfolio\.com", u, re.I)
    if m:
        return {"backend": "appfolio_smart", "url": f"https://{m.group(1)}.appfolio.com/listings",
                "params": {"portal": f"https://{m.group(1)}.appfolio.com", "names": names[:3],
                           "lat": (b or {}).get("lat"), "lng": (b or {}).get("lng"), "street": _street_key((b or {}).get("address"))}}
    m = re.search(r"https?://((?!www\.)[\w-]+)\.managebuilding\.com", u, re.I)
    if m:
        return {"backend": "buildium_search", "url": f"https://{m.group(1)}.managebuilding.com/Resident/public/rentals",
                "params": {"address_match": (b or {}).get("address_match") or []}}
    if re.search(r"/[a-z][a-z-]+/[a-z0-9][a-z0-9-]+/(?:student|conventional)/?(?:$|[?#])", u, re.I):
        # Entrata portal path (own site or *.prospectportal.com): the 2026 fee-card template reader
        return {"backend": "entrata_fp_cards", "url": u.split("?")[0], "params": {}}
    return None


def hop_targets(html_by_kind, meta, cfg=None, b=None):
    """Hop targets from the building's own home and floor-plans pages (saved HTML). Returns
    {"routes": [cand], "pages": [(url, why)], "pdfs": [(url, why)], "portal_links": [url]}, ranked portal routes
    first, then PDFs, then pages, at most HOP_MAX in all. Never a listing site or a locator."""
    pages_meta = (meta or {}).get("pages") or {}
    saved = {(v or "").split("#")[0].rstrip("/") for v in pages_meta.values()}
    routes, pdfs, pages, portal_links, seen = [], [], [], [], set()
    names = [(b or {}).get("canonical_name") or ""] + list((b or {}).get("aliases") or [])
    # a saved page that is itself a known portal page (Entrata /<city>/<slug>/conventional/, SecureCafe) gets the
    # portal's reader too: the first pass may have run only the browser parser on it
    for k in SCAN_KINDS:
        u = pages_meta.get(k)
        r = route(u, b) if u else None
        if r and all(x["url"] != r["url"] for x in routes):
            r["why"] = f"hop: saved {k} page is a portal page -> {r['backend']}"
            routes.append(r)
    for k in SCAN_KINDS:
        h = html_by_kind.get(k)
        if not h:
            continue
        base = pages_meta.get(k) or (meta or {}).get("seed") or ""
        own = urlparse(base).netloc.lower().replace("www.", "")
        for u, t, kind in _raw_links(h, base):
            key = u.split("#")[0].rstrip("/")
            host = urlparse(u).netloc.lower().replace("www.", "")
            if key in seen or SKIP_HOST.search(host) or _blocked(u, cfg):
                continue
            seen.add(key)
            portal = bool(PORTAL_HOST.search(host))
            if key in saved and not (portal or re.search(r"/(?:student|conventional)/?(?:$|[?#])", u)):
                continue
            r = route(u, b) if (portal or re.search(r"/(?:student|conventional)/?(?:$|[?#])", u)) else None
            if r and r["backend"] == "entrata_fp_cards" and host != own and not _shares_name(u, names):
                r = None        # template leftovers link other properties' Entrata portals (Scandia -> Indianapolis)
            if r and (host == own or portal or _shares_name(u, names)):
                if portal and not NOT_LEASING.search(u):
                    portal_links.append(u)
                elif portal:
                    portal_links.append(r["url"])
                if all(x["url"] != r["url"] for x in routes):
                    r["why"] = f"hop: portal link '{t[:40]}' on {k} -> {r['backend']}"
                    routes.append(r)
                continue
            if ASSET.search(u):
                continue
            if portal:
                if NOT_LEASING.search(u):
                    continue
                portal_links.append(u)
                if not FORM_URL.search(u):
                    pages.append((u, f"hop: portal page '{t[:40]}' on {k}"))
                continue
            if re.search(r"\.pdf(?:$|[?#])", u, re.I):
                if PDF_TEXT.search(t + " " + u.rsplit("/", 1)[-1]) and not re.search(r"application", t + u, re.I):
                    pdfs.append((u, f"hop: PDF '{t[:40] or u.rsplit('/', 1)[-1][:40]}' on {k}"))
                continue
            if FORM_URL.search(u) or NOT_LEASING.search(u):
                continue
            if APPLY_ONLY.search(t) and not FP_PATH.search(u):
                continue        # an "Apply" link counts only when it lands on a floor-plan / availability path
            if kind == "iframe" or ((HOP_TEXT.search(t) or HOP_PATH.search(urlparse(u).path)) and host == own):
                pages.append((u, f"hop: link '{t[:40]}' on {k}"))
    pages = sorted(pages, key=_hop_rank)
    budget = HOP_MAX
    routes = routes[:budget]
    budget -= len(routes)
    pdfs = pdfs[:min(2, budget)]
    budget -= len(pdfs)
    return {"routes": routes, "pdfs": pdfs, "pages": pages[:max(0, budget)], "portal_links": list(dict.fromkeys(portal_links))}


def _hop_rank(page):
    """Floor plans / availability / pricing / portal floor-plan paths first, other leasing links next, Apply last."""
    u, why = page
    if FP_PATH.search(u):
        return 0
    if re.search(r"'\W*apply", why, re.I):
        return 2
    return 1


def form_page(h, text=None):
    """An application / sign-in / contact form: a password field, or an email field in a form, and no $ price."""
    text = page_text(h) if text is None else text
    if re.search(r"\$\s?\d", text):
        return False
    if re.search(r"<input[^>]+type=[\"']?password", h, re.I):
        return True
    return bool(re.search(r"<form", h, re.I) and re.search(r"<input[^>]+type=[\"']?email|name=[\"']?email", h, re.I)
                and len(text) < 6000)


def _shares_name(u, names):
    toks = {t for n in names for t in re.findall(r"[a-z0-9]{4,}", (n or "").lower())} - {"apartments", "apartment", "homes", "townhomes", "condos", "living"}
    low = u.lower()
    return any(t in low for t in toks)


def hop(b, meta, html_by_kind, cfg, detect_fn, dom_backends=()):
    """Follow one hop. Returns {"cands": [adapter candidates], "texts": [(text, url)], "pdf_urls", "page_urls",
    "portal_links", "visited"}. Candidates come from route() and from detect() run on each hop page (HTTP backends
    only: no saved-HTML params, no browser DOM parsers)."""
    tg = hop_targets(html_by_kind, meta, cfg, b)
    cands = list(tg["routes"])
    texts, visited, page_urls, pdf_urls = [], [], [], []
    for u, why in tg["pages"]:
        try:
            h = _live_html(u)
        except Exception:
            h = ""
        tx = page_text(h) if h else ""
        if h and form_page(h, tx):
            visited.append({"url": u, "why": why, "chars": len(h), "skipped": "form page (application / sign-in / contact)"})
            continue
        visited.append({"url": u, "why": why, "chars": len(h)})
        if not h:
            continue
        texts.append((tx, u))
        page_urls.append(u)
        meta2 = {"pages": {"floorplans": u}, "slug": (meta or {}).get("slug", "")}
        try:
            for c in detect_fn(b, meta2, {"floorplans": h}, cfg):
                if (c.get("params") or {}).get("html_files") or c["backend"] in dom_backends:
                    continue
                if all(x["url"] != c["url"] or x["backend"] != c["backend"] for x in cands):
                    cands.append(dict(c, why=f"{why}; {c['why']}"))
        except Exception:
            pass
        # a hop page's own portal links (an /availability page that embeds a SightMap / ResMan iframe)
        for u2, t2, _k in _raw_links(h, u):
            r = route(u2, b) if PORTAL_HOST.search(urlparse(u2).netloc) and not _blocked(u2, cfg) else None
            if r and FORM_URL.search(r["url"]) and not FP_PATH.search(r["url"]):
                r = None
            if r and all(x["url"] != r["url"] for x in cands):
                cands.append(dict(r, why=f"{why} -> portal link '{t2[:30]}' -> {r['backend']}"))
                tg["portal_links"].append(u2)
    for u, why in tg["pdfs"]:
        try:
            t = _pdf_page_text(u)
        except Exception as e:
            visited.append({"url": u, "why": why, "error": str(e)[:80]})
            continue
        visited.append({"url": u, "why": why, "chars": len(t)})
        texts.append((t, u))
        pdf_urls.append(u)
    return {"cands": cands[:HOP_MAX + 4], "texts": texts, "page_urls": page_urls, "pdf_urls": pdf_urls,
            "portal_links": list(dict.fromkeys(tg["portal_links"])), "visited": visited,
            "routes": [r["url"] for r in tg["routes"]]}


# ---------------------------------------------------------------------------------------------------------------------
# 3. Evidence for no_public_pricing
# ---------------------------------------------------------------------------------------------------------------------
NO_PRICE = re.compile(
    r"call (?:us |the office |our office )?(?:today |now )?(?:for|about) (?:current |our )?(?:pricing|prices|rates|rent|details|"
    r"availability and pricing|specials and pricing)|"
    r"contact (?:us|the leasing office|our leasing (?:office|team)|the office|our office)(?: today| now)? (?:for|about|to get) "
    r"(?:current |our |the latest )?(?:pricing|prices|rates|rent|availability and pricing|pricing and availability)|"
    r"(?:pricing|prices|rates?) (?:is |are )?(?:coming soon|available (?:upon|on) request|to be announced|tbd|tba)|"
    r"inquire (?:for|about) (?:pricing|rates|rent)|request (?:pricing|a quote)|price (?:upon|on) request|"
    r"call for (?:pricing|details|rates)|pricing coming soon|ask (?:us )?about (?:pricing|our rates)|"
    r"(?:email|text) (?:us )?for (?:pricing|rates)", re.I)


def find_quote(text):
    m = NO_PRICE.search(text or "")
    if not m:
        return None
    return " ".join(text[max(0, m.start() - 40):m.end() + 40].split())


def evidence(texts, portal_links, when=None):
    """texts: [(text, url)] of the home and floor-plans pages. Valid evidence = a quoted no-price phrase AND no
    leasing-portal link. Returns {"valid", "quote", "url", "checked_at", "portal_links", "why"}."""
    when = when or time.strftime("%Y-%m-%d")
    q = next(((find_quote(t), u) for t, u in texts if find_quote(t)), (None, None))
    ok = bool(q[0]) and not portal_links
    why = "quote found, no portal link" if ok else ("portal link found: follow it before calling it unpriced" if portal_links
                                                    else "no no-price phrase on the home / floor-plans page")
    return {"valid": ok, "quote": q[0], "url": q[1], "checked_at": when, "portal_links": list(portal_links)[:5], "why": why}


# ---------------------------------------------------------------------------------------------------------------------
# 7. Layout QC (report only)
# ---------------------------------------------------------------------------------------------------------------------
PLAN_IMG = re.compile(r"floor[-_ ]?plan|floorplan|/fp[-_/]|[-_/]fp\d|layout|unit[-_ ]?plan|\bplan[-_ ]?[a-z]?\d", re.I)
NOT_PLAN_IMG = re.compile(r"logo|icon|sprite|placeholder|coming[-_ ]?soon|banner|hero|favicon|\.svg|\.gif", re.I)
# a row "has a plan name" when its label carries anything beyond bed / bath / descriptor words: a plan code (A1, 0A1, 4x4D2,
# 2X2B-1000), a word ("The Century", "Aspen"), a letter or unit number; "2 Bed / 2 Bath", "One Bedroom One Bath",
# "1 Bedroom Upgraded" have none
DESCRIPTOR = {"bed", "beds", "bedroom", "bedrooms", "bath", "baths", "bathroom", "bathrooms", "br", "ba", "bd", "studio", "studios",
              "apartment", "apartments", "apt", "unit", "units", "flat", "flats", "townhome", "townhomes", "townhouse", "loft",
              "lofts", "upgraded", "upgrade", "renovated", "affordable", "market", "private", "shared", "large", "small",
              "premium", "classic", "standard", "deluxe", "with", "balcony", "den", "and", "the", "plan", "floor", "floorplan",
              "one", "two", "three", "four", "five", "six", "efficiency", "duplex", "single", "double", "suite", "room",
              "rooms", "advertised", "range", "from", "rent", "property", "wide", "low", "per", "call", "pricing", "near",
              "furnished", "unfurnished", "corner", "end", "middle", "level", "story", "garden", "penthouse", "no", "active",
              "listings", "listed", "extraction", "failed", "space", "home", "homes", "half", "full", "as", "to", "of",
              "in", "or", "bedroom", "w"}


def has_plan_name(name):
    name = str(name or "")
    if not name or name.startswith("("):
        return False
    for t in re.findall(r"[A-Za-z0-9]+(?:\.[0-9]+)?", name):
        if t.lower() in DESCRIPTOR or t.lower() in ("a", "x") or re.fullmatch(r"\d(?:\.\d)?", t):
            continue
        return True
    return False




def _plan_images(h):
    out = set()
    for m in re.finditer(r"(?is)<img\b[^>]*>", h or ""):
        tag = m.group(0)
        src = re.search(r"""(?:data-src|data-lazy-src|src)\s*=\s*["']([^"']+)""", tag)
        alt = re.search(r"""alt\s*=\s*["']([^"']*)""", tag)
        s, a = (src.group(1) if src else ""), (alt.group(1) if alt else "")
        if not s or NOT_PLAN_IMG.search(s):
            continue
        if PLAN_IMG.search(s) or PLAN_IMG.search(a):
            out.add((re.sub(r"[?#].*$", "", s), a.strip()))
    return out


def _jsonld_names(h):
    names = set()
    for m in re.finditer(r'"@type"\s*:\s*"FloorPlan"[^{}]{0,400}?"name"\s*:\s*"([^"]{1,40})"', h or "", re.I):
        names.add(m.group(1).strip().lower())
    return names


def named_rows(rows):
    return [r for r in rows if has_plan_name(r.get("name") or r.get("unit_or_floorplan_label"))]


def layout_qc(rows, html_by_kind):
    """Report-only flags (fix 7). rows are converted rows ({"name", ...}) or legacy rows."""
    hs = [html_by_kind[k] for k in ("floorplans", "floorplans2", "fpdetail", "home") if html_by_kind.get(k)]
    if not hs:
        return []
    imgs = set().union(*[_plan_images(h) for h in hs])
    n_img = len({s for s, _a in imgs})
    real = [r for r in rows if not str(r.get("name") or r.get("unit_or_floorplan_label") or "").startswith("(")]
    flags = []
    if real and n_img >= 2 and not named_rows(real):
        flags.append(f"layout_qc:page_shows_{n_img}_plan_images_rows_have_no_plan_names")
    if not real:
        named = set().union(*[_jsonld_names(h) for h in hs])
        named |= {a.lower() for _s, a in imgs if a and has_plan_name(a) and len(a) <= 40
                  and not re.search(r"^image|^photo|^img|logo", a, re.I)}
        if len(named) >= 2:
            flags.append(f"layout_qc:named_plans_on_page_{len(named)}_rows_0")
        elif n_img >= 2:
            flags.append(f"layout_qc:page_shows_{n_img}_plan_images_rows_0")
    return flags
