"""Fill empty management_company from evidence the build already has (2026-12-17: 1,727 of 2,877 new profiles had none).

Evidence, strongest first; each proposal keeps its evidence and source URL:
  A. appfolio   - the rent source is <sub>.appfolio.com: that portfolio's listing detail page names the company under
                  "Contact Us" (one request per portfolio, cached).
  B. operator   - the website, or a link on the building's saved pages, is on a known operator domain (OPERATORS below,
                  plus domains where 3+ buildings in our data already agree on one manager and the domain is not
                  the building's own).
  C. managed_by - saved page text "managed by <Company>" / "professionally managed by <Company>".
Condos: many are run by one company across a cluster of complexes (an association manager like G&B Management at UT,
or a leasing firm like 512 Realty that rents most units). A condo takes only tiers A and C (a portfolio feed that
lists it, or "managed by" text), never a domain guess; the rest is a search job (PLAYBOOK Part 2 §2f).

Writes data/_orchestration/management_finds_<date>.json. With --apply, fills only empty management_company fields in
data/<campus>/out/buildings.json (backup in data/<campus>/cache/buildings.before_mgmt.json) and in
roster_enrich.json "manager" when that file exists, so a later build_json keeps it.

  python3 management_fill.py [campus ...] [--live] [--apply]

  E. site footer (--live) - the building's own home page: resident-portal host (AppFolio), "managed by", or a
                  copyright line naming a company that is not the building itself.
"""
import argparse, datetime as dt, html, json, re, shutil, subprocess
from collections import Counter, defaultdict
from pathlib import Path

from common import UA

DATA = Path(__file__).resolve().parent.parent / "data"
OPERATORS = {  # domain -> company (national / regional student and multifamily operators)
    "americancampus.com": "American Campus Communities", "greystar.com": "Greystar", "landmarkproperties.com": "Landmark Properties",
    "assetliving.com": "Asset Living", "cardinalgroup.co": "Cardinal Group Management", "peakmade.com": "PeakMade Real Estate",
    "choosefoundation.com": "Foundation (PeakMade)", "campusadvantage.com": "Campus Advantage", "corespaces.com": "Core Spaces",
    "yugo.com": "Yugo", "trinitas.com": "Trinitas Ventures", "piercepropertymanagement.com": "Pierce Education Properties",
    "capstonemanagement.com": "Capstone Management", "rpmliving.com": "RPM Living", "bellpartnersinc.com": "Bell Partners",
    "cortland.com": "Cortland", "avalonbay.com": "AvalonBay Communities", "equityapartments.com": "Equity Residential",
    "essexapartmenthomes.com": "Essex Property Trust", "bozzuto.com": "Bozzuto", "lincolnapts.com": "Lincoln Property Company",
    "mark-taylor.com": "Mark-Taylor", "zendoor.com": "Zendoor", "acoraam.com": "Acora Asset Management", "uhc.com": None,
    "mgproperties.com": "MG Properties", "fpimgt.com": "FPI Management", "weidner.com": "Weidner Apartment Homes",
    "maac.com": "MAA", "camdenliving.com": "Camden", "morguard.com": "Morguard", "tfrpm.com": None,
    "thrivecos.com": "Thrive Companies", "vellumliving.com": "Vellum Living", "knrpm.com": "KNR Property Management",
}
CO = r"(?:LLC|L\.L\.C\.|Inc\.?|Management|Mgmt\.?|Properties|Property Management|Group|Realty|Residential|Living|Associates|Companies|Company|Partners|Real Estate|Communities|Corporation|Corp\.?|Ventures)"
MANAGED = re.compile(r"(?i:(?:professionally\s+)?managed\s+by)\s*:?\s*((?:[A-Z][A-Za-z0-9&.'-]*\s*,?\s*){0,5}?" + CO + r")\b")
NOT_COMPANY = re.compile(r"^(the|our|a|an|professional|experienced|local|caring|dedicated|copyright|contact|resident|parking)\b|owner|association|board|premier", re.I)


def get(url, t=20):
    r = subprocess.run(["curl", "-sL", "-A", UA, "--compressed", "--max-time", str(t), "-w", "\n%{http_code}", url], capture_output=True)
    b = r.stdout.decode("utf-8", "ignore")
    b, _, code = b.rpartition("\n")
    return code, b


_AF = {}


def appfolio_company(sub):
    if sub not in _AF:
        _AF[sub] = (None, None)
        code, page = get(f"https://{sub}.appfolio.com/listings")
        det = re.findall(r'/listings/detail/[a-f0-9-]{20,}', page) if code == "200" else []
        if det:
            url = f"https://{sub}.appfolio.com{det[0]}"
            code, d = get(url)
            L = [" ".join(x.split()) for x in html.unescape(re.sub(r"<[^>]+>", "\n", re.sub(r"<script.*?</script>|<style.*?</style>", "", d, flags=re.S))).split("\n") if x.strip()]
            phone = re.compile(r"^\(?\d{3}\)?[ .-]?\d{3}[ .-]\d{4}$")
            for i, x in enumerate(L):            # "Contact Us" block: the line just before the phone number is the company
                if x == "Contact Us":
                    for j in range(i + 1, min(i + 6, len(L) - 1)):
                        if phone.match(L[j + 1]) and not L[j].endswith(":"):
                            _AF[sub] = (L[j], url)
                            break
                    if _AF[sub][0]:
                        break
    return _AF[sub]


MANAGERISH = re.compile(r"\b(Management|Mgmt|Property|Properties|Realty|Real Estate|Associates|Living|Group|Residential|Communities|Partners|Company|Companies|Organization)\b", re.I)
NOT_MANAGER = re.compile(r"\b(Apartments?|Investors?|Owners?|Flats|Manor LLC|Housing [IVX]+|Housing, LLC)\b|^(Experience|Discover|Welcome)\b", re.I)


def managerish(name):
    """A portfolio contact or a "managed by" line names the manager only when it reads like a management company."""
    return bool(name) and bool(MANAGERISH.search(name)) and not NOT_MANAGER.search(name)


def host(u):
    return re.sub(r"^https?://(www\.)?", "", u or "").split("/")[0].lower()


def learned_domains():
    """domain -> manager where 3+ buildings on that domain already agree, the domain holds 3+ different buildings."""
    dom = defaultdict(Counter)
    for f in DATA.glob("*/out/buildings.json"):
        for b in json.loads(f.read_text()):
            if b.get("management_company") and b.get("website_url"):
                dom[host(b["website_url"])][b["management_company"]] += 1
    out = {}
    for h, c in dom.items():
        m, n = c.most_common(1)[0]
        if n >= 3 and n == sum(c.values()):
            out[h] = m
    return out


COPY = re.compile(r"(?:©|&copy;|copyright)\s*(?:\d{4}\s*[-–]?\s*(?:\d{4})?\s*)?(?:by\s+)?([A-Z][A-Za-z0-9&.,' -]{2,70}?)(?=\s*(?:[.|•]|All rights|\d|$))", re.I)


def live_footer(b, d):
    """Tier E (--live): the building's own home page, saved or fetched. Resident-portal host first (an AppFolio or
    Buildium login names the manager), then "managed by", then a copyright line naming a company that is not the
    building itself."""
    from webtext import fetch_html
    raw = d / "raw" / b["objectID"] / "home.html"
    try:
        h = raw.read_text(errors="ignore") if raw.exists() else fetch_html(b["website_url"], d / "cache" / "mgmt_live", render="never")
    except Exception:
        h = None
    if not h:
        return None
    for sub in dict.fromkeys(re.findall(r"https?://([a-z0-9-]+)\.appfolio\.com", h)):
        name, url = appfolio_company(sub)
        if name and managerish(name):
            return ("E", "portal_appfolio", name, url, f"resident portal {sub}.appfolio.com on the site")
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", h, flags=re.S)))
    mm = MANAGED.search(t)
    if mm and not NOT_COMPANY.search(mm.group(1).strip()):
        return ("E", "site_managed_by", mm.group(1).strip(" ,.-"), b["website_url"], mm.group(0)[:120])
    own = {w for w in re.findall(r"[a-z]{4,}", b["canonical_name"].lower())} - {"apartments", "apartment", "condos", "lofts", "place", "house"}
    for m in COPY.finditer(t):
        name = re.sub(r"\s*(?:Designed|Website|Powered|Built|Developed|Site|Web design)\s+by\b.*$", "", m.group(1), flags=re.I).strip(" ,.-")
        words = set(re.findall(r"[a-z]{4,}", name.lower()))
        if managerish(name) and not (own & words) and not re.search(r"appfolio|entrata|realpage|rentcafe|yardi|g5|wordpress|squarespace|wix|duda|sightmap|rentgrata|knock", name, re.I):
            return ("E", "site_copyright", name, b["website_url"], m.group(0)[:120])
    return None


def propose(campus, learned, src=None, live=False):
    d = DATA / campus
    B = json.loads((src or d / "out/buildings.json").read_text())
    cfg = {p["objectID"]: p for p in json.loads((d / "listing_config.json").read_text())["properties"]} if (d / "listing_config.json").exists() else {}
    out = []
    for b in B:
        if b.get("management_company"):
            continue
        condo = b.get("property_type") == "condo"
        oid, ev = b["objectID"], None
        src = (cfg.get(oid) or {}).get("url") or ""
        m = re.match(r"https?://([a-z0-9-]+)\.appfolio\.com", src)
        if m:
            name, url = appfolio_company(m.group(1))
            if name:
                ev = ("A", "appfolio", name, url, f"rent source {m.group(1)}.appfolio.com, listing contact")
        if not ev:
            hs = [] if condo else [host(b.get("website_url"))]
            raw = d / "raw" / oid
            pages = [p.read_text(errors="ignore") for p in raw.glob("*.html")][:6] if raw.exists() else []
            for p in pages if not condo else []:
                hs += [host(u) for u in re.findall(r'href="(https?://[^"#?]+)"', p)]
            for h in hs:
                k = next((dom for dom in OPERATORS if h == dom or h.endswith("." + dom)), None)
                if k and OPERATORS[k]:
                    ev = ("B", "operator", OPERATORS[k], b.get("website_url"), f"link to {k}")
                    break
                if h in learned and h != host(b.get("website_url")) or (h == host(b.get("website_url")) and h in learned and "/" in (b.get("website_url") or "").split(h, 1)[-1].strip("/")):
                    ev = ("B", "learned_domain", learned[h], b.get("website_url"), f"domain {h} is that manager's in 3+ buildings")
                    break
            if not ev:
                for p in pages:
                    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", p, flags=re.S)))
                    mm = MANAGED.search(t)
                    if mm and not NOT_COMPANY.search(mm.group(1).strip()):
                        ev = ("C", "managed_by", mm.group(1).strip(" ,.-"), b.get("website_url"), mm.group(0)[:120])
                        break
        if not ev and live and not condo and b.get("website_url"):
            ev = live_footer(b, d)
        if ev and ev[1] in ("appfolio", "managed_by") and not managerish(ev[2]):
            ev = None
        if ev:
            out.append({"campus": campus, "objectID": oid, "name": b["canonical_name"], "tier": ev[0], "method": ev[1],
                        "management_company": ev[2], "source_url": ev[3], "evidence": ev[4]})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("campuses", nargs="*")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--live", action="store_true", help="tier E: read each remaining building's own home page footer")
    a = ap.parse_args()
    cs = a.campuses or sorted(p.parent.parent.name for p in DATA.glob("*/publish/new_profiles.json"))
    learned = learned_domains()
    allp = []
    for c in cs:
        p = propose(c, learned, live=a.live)
        allp += p
        print(c, len(p), Counter(x["method"] for x in p).most_common(), flush=True)
    f = DATA / "_orchestration" / f"management_finds_{dt.date.today()}.json"
    old = json.loads(f.read_text()) if f.exists() else []      # keep earlier runs' evidence; newest proposal wins
    seen = {(x["campus"], x["objectID"]) for x in allp}
    f.write_text(json.dumps([x for x in old if (x["campus"], x["objectID"]) not in seen] + allp, indent=1))
    print("->", f)
    if not a.apply:
        return
    by = defaultdict(dict)
    for x in allp:
        by[x["campus"]][x["objectID"]] = x["management_company"]
    for c, m in by.items():
        d = DATA / c
        (d / "cache").mkdir(exist_ok=True)
        shutil.copy(d / "out/buildings.json", d / "cache/buildings.before_mgmt.json")
        B = json.loads((d / "out/buildings.json").read_text())
        for b in B:
            if not b.get("management_company") and b["objectID"] in m:
                b["management_company"] = m[b["objectID"]]
        (d / "out/buildings.json").write_text(json.dumps(B, indent=1))
        re_f = d / "roster_enrich.json"
        if re_f.exists():
            shutil.copy(re_f, d / "cache/roster_enrich.before_mgmt.json")
            R = json.loads(re_f.read_text())
            rows = R if isinstance(R, list) else R.get("buildings", [])
            from enrich_site import slugify     # roster rows are keyed by slugified canonical_name, not objectID
            for r in rows:
                k = slugify(r["canonical_name"]) if r.get("canonical_name") else r.get("objectID")
                if k in m and not r.get("manager"):
                    r["manager"] = m[k]
            re_f.write_text(json.dumps(R, indent=1))
        print(c, "applied", len(m))


if __name__ == "__main__":
    main()
