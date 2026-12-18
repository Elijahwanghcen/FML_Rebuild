"""Shared helpers: env, cached HTTP, geo math, name normalisation, Places call log."""
import csv, hashlib, json, math, os, re, time, urllib.request, urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
# One browser UA for every fetch (HTTP adapters, Playwright, curl). Keep it a CURRENT Chrome, full 4-part version:
# 2026-12-13 SiteGround (35.209.150.94: 8 A&M + 4 UT sites) reset every request carrying Chrome/126 while Chrome/143+
# passed; "Chrome/130.0" (2-part) got 403s before. Bump it with Chrome (navigator.userAgent in a real browser), or set FML_UA.
UA = os.environ.get("FML_UA") or "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36"
os.environ.setdefault("FML_UA", UA)   # child node scripts (render.js, dom_*.js, ua_preload.js) read it
# One shared scrape browser for every node child (render.js, fingerprint.js, dom_*.js): see shared_browser.js
_SB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared_browser.js")
if _SB not in os.environ.get("NODE_OPTIONS", ""):
    os.environ["NODE_OPTIONS"] = (os.environ.get("NODE_OPTIONS", "") + f" --require {_SB}").strip()


def load_env():
    p = ROOT / ".env"
    if p.exists():
        for line in p.read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


# Listing aggregators (ILS) and campus directories built on them. They are NEVER a scraping destination for rent, floor plans,
# amenities, photos or a building's website. Local realtor / property-manager firms (uptownrealtyaustin.com, westsidegroup.com ...)
# are NOT in this list: they are the building's own leasing channel and are read like a first-party site.
ILS_HOSTS = re.compile(
    r"(^|\.)(rentcollegepads|zillow|redfin|realtor|trulia|hotpads|zumper|apartments|apartmentfinder|apartmentguide|apartmentlist|"
    r"forrent|rent|rentable|padmapper|apartmentratings|rentals|homes|loopnet|costar|uloop|collegerentals|housingscout|"
    r"studentrentals|streeteasy|airbnb|vrbo)\.(com|net|co|org)$|"
    r"(^|\.)(housing\.offcampus|offcampus|offcampushousing|aggiesearch)\.[a-z.]+$|^housing\.offcampus\.", re.I)


def is_ils(url, cfg=None):
    """True when `url` is a listing aggregator or a campus off-campus directory (RentCollegePads / CoStar white-labels)."""
    from urllib.parse import urlparse
    u = url or ""
    h = urlparse(u if "://" in u else "http://" + u).netloc.lower().replace("www.", "")
    if not h:
        return False
    if ILS_HOSTS.search(h) or re.search(r"/housing/property/|/off-campus-housing/", u):
        return True
    if h in LOCATOR_HOSTS:              # a local locator is a last-resort source, not a listing site (is_locator)
        return False
    if cfg:
        extra = [x for k in ("rcp_urls", "ocp_base") for x in (cfg.get(k) if isinstance(cfg.get(k), list) else [cfg.get(k)]) if x]
        for x in extra + list(cfg.get("ils_hosts", [])):
            xh = urlparse(x if "://" in x else "http://" + x).netloc.lower().replace("www.", "")
            if xh and (h == xh or h.endswith("." + xh)):
                return True
    return False


# Local apartment locators (Elijah, 2026-12-15): allowed ONLY as the last fallback, when the building has no site of its own
# (no own website, manager page or portal). They are not listing sites (is_ils stays False), but every ranking step puts
# them after any other source and their pins say source_type "locator". National portals stay in ILS_HOSTS.
LOCATOR_HOSTS = {"407apartments.com", "swamprentals.com", "gatorrentals.com", "realvista.com"}       # curated; add a host when a pass records a new local locator
LOCATOR_HOST_RX = re.compile(r"apartment-?locat|apt-?locat|locating\.|locators?\.|apartmentfinders|aptfinders|apartment-?hunters", re.I)
LOCATOR_NAME_RX = re.compile(r"\b(?:apartment|apt|housing|rental)s? (?:locators?|locating|finders|hunters)\b|\blocating service\b", re.I)


def is_locator(url, name=None):
    """True for a local apartment locator: a curated host, a host built from locator words, or a site / page name saying
    "apartment locator" / "apartment finders". A national listing portal is never a locator (is_ils wins)."""
    from urllib.parse import urlparse
    u = url or ""
    h = urlparse(u if "://" in u else "http://" + u).netloc.lower().replace("www.", "")
    if h and ILS_HOSTS.search(h):
        return False
    if h and (h in LOCATOR_HOSTS or any(h.endswith("." + x) for x in LOCATOR_HOSTS) or LOCATOR_HOST_RX.search(h)):
        return True
    return bool(name and LOCATOR_NAME_RX.search(name))


def campus(slug):
    cfg = json.loads((ROOT / "campuses" / f"{slug}.json").read_text())
    cfg["slug"] = slug
    d = DATA / slug
    (d / "cache").mkdir(parents=True, exist_ok=True)
    cfg["dir"] = d
    return cfg


def haversine_m(a, b, c, d):
    R = 6371000.0
    p1, p2 = math.radians(a), math.radians(c)
    dp, dl = p2 - p1, math.radians(d - b)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def offset(lat, lng, dn_m, de_m):
    return (lat + dn_m / 111320.0, lng + de_m / (111320.0 * math.cos(math.radians(lat))))


# Words that carry no identity. "house", "place", "square" DO carry identity
# (Cameron House vs Montgomery House), so they stay.
STRIP = {"apartments", "apartment", "apts", "apt", "condominiums", "condominium", "condos",
         "condo", "the", "at", "on", "of", "student", "living", "housing", "homes", "home",
         "residences", "residence", "luxury", "townhomes", "townhouses", "flats", "lofts",
         "and", "a", "by", "llc", "community", "communities", "off", "campus"}


def norm_name(s, city_words=()):
    s = (s or "").lower().replace("&", " and ")
    s = re.sub(r"[’'`]", "", s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    toks = [t for t in s.split() if t not in STRIP and t not in city_words]
    return " ".join(toks)


_SUF = {"street": "st", "avenue": "ave", "boulevard": "blvd", "drive": "dr", "road": "rd",
        "lane": "ln", "court": "ct", "place": "pl", "parkway": "pkwy", "highway": "hwy",
        "north": "n", "south": "s", "east": "e", "west": "w", "half": "1/2"}


_TYPES = {"st", "ave", "blvd", "dr", "rd", "ln", "ct", "pl", "pkwy", "hwy", "way", "trl", "cir", "ter", "loop", "row"}


def norm_addr(s):
    """First line of an address -> 'number street' key ('904 w 22 1/2 st')."""
    s = (s or "").lower().split(",")[0]
    s = re.sub(r"\b(apt|unit|ste|suite|#)\s*[\w-]+$", "", s)
    s = re.sub(r"[^a-z0-9/ ]+", " ", s)
    toks = [_SUF.get(t, t) for t in s.split()]
    toks = [re.sub(r"(\d+)(st|nd|rd|th)$", r"\1", t) for t in toks]
    # drop a trailing city/state/zip that was not comma-separated ("701 W 28th St Austin TX 78705")
    idx = [i for i, t in enumerate(toks) if t in _TYPES and i >= 2]
    if idx:
        toks = toks[:idx[-1] + 1]
    return " ".join(toks)


def street_number(s):
    m = re.match(r"\s*(\d+)", s or "")
    return m.group(1) if m else None


# ---- Site permission switch (2026-12-17) -----------------------------------------------------------------------
# data/site_permissions.json lists hosts that ban automated reads (robots.txt / terms) or that we were asked to leave
# alone. "enabled": false = every fetch (http_get, fetch_html, every pinned adapter) refuses the host; flip it to true
# once the owner's written OK is recorded in "permission". Hosts not in the file are unaffected.
class SiteDisabled(Exception):
    pass


_PERM = None


def site_permissions(reload=False):
    global _PERM
    if _PERM is None or reload:
        p = Path(__file__).resolve().parent.parent / "data" / "site_permissions.json"
        _PERM = json.loads(p.read_text()).get("hosts", {}) if p.exists() else {}
    return _PERM


def site_enabled(url):
    """(enabled, entry). A host matches itself and its subdomains (securecafe.com covers x.securecafe.com)."""
    from urllib.parse import urlparse
    h = urlparse(url if "://" in (url or "") else "http://" + (url or "")).netloc.lower().replace("www.", "")
    P = site_permissions()
    for k, e in P.items():
        k = k.lower().replace("www.", "")
        if h == k or h.endswith("." + k):
            return bool(e.get("enabled")), e
    return True, None


def require_enabled(url):
    if os.environ.get("FML_PERMISSION_PROBE") == "1":     # block_check.py feasibility probe: one request, nothing stored
        return
    ok, e = site_enabled(url)
    if not ok:
        raise SiteDisabled(f"site switched off in data/site_permissions.json ({e.get('ban')}): {url.split('?')[0]}")


def http_get(url, cache_dir=None, timeout=30, headers=None, sleep=0.0, binary=False):
    require_enabled(url)
    key = hashlib.sha1(url.encode()).hexdigest()[:20]
    cp = Path(cache_dir) / key if cache_dir else None
    if cp and cp.exists():
        b = cp.read_bytes()
        return b if binary else b.decode("utf-8", "replace")
    h = {"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"}
    h.update(headers or {})
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        b = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            import gzip
            b = gzip.decompress(b)
    if cp:
        cp.parent.mkdir(parents=True, exist_ok=True)
        cp.write_bytes(b)
    if sleep:
        time.sleep(sleep)
    return b if binary else b.decode("utf-8", "replace")


# ---- Google Places (New). Every billable call is cached and logged. -------
PRICE = {"searchNearby": 0.035, "searchText": 0.035, "details": 0.02}


def places_post(cfg, endpoint, body, fieldmask):
    load_env()
    cdir = cfg["dir"] / "cache" / "places"
    cdir.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha1((endpoint + json.dumps(body, sort_keys=True) + fieldmask).encode()).hexdigest()[:20]
    cp = cdir / f"{key}.json"
    if cp.exists():
        return json.loads(cp.read_text())
    req = urllib.request.Request(
        f"https://places.googleapis.com/v1/places:{endpoint}",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json",
                 "X-Goog-Api-Key": os.environ["GOOGLE_PLACES_API_KEY"],
                 "X-Goog-FieldMask": fieldmask})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            out = json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"places {endpoint} {e.code}: {e.read().decode()[:400]}")
    cp.write_text(json.dumps(out))
    log = cfg["dir"] / "places_call_log.csv"
    new = not log.exists()
    with open(log, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["ts", "endpoint", "est_usd", "n_results", "note"])
        w.writerow([time.strftime("%Y-%m-%dT%H:%M:%S"), endpoint, PRICE.get(endpoint, 0.035),
                    len(out.get("places", [])), json.dumps(body)[:120]])
    time.sleep(0.12)
    return out


def places_spend(cfg):
    log = cfg["dir"] / "places_call_log.csv"
    if not log.exists():
        return 0.0
    return sum(float(r["est_usd"]) for r in csv.DictReader(open(log)))


def name_sim(a, b):
    """Similarity of two *normalised* names, 0-100. token_set_ratio alone is unsafe: it scores 100 whenever one
    name's tokens are a subset of the other's ('salado' vs 'salado place' vs 'casa de salado' are 3 buildings),
    so the subset score only counts when the shorter name has >= 2 tokens."""
    from rapidfuzz import fuzz
    if not a or not b:
        return 0
    ta, tb = a.split(), b.split()
    s = max(fuzz.token_sort_ratio(a, b), fuzz.ratio(a.replace(" ", ""), b.replace(" ", "")))
    if min(len(ta), len(tb)) >= 2:
        s = max(s, fuzz.token_set_ratio(a, b))
    return s
