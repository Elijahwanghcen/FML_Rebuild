"""Buildings whose only website is a manager's home page: raw/<slug>/ is filled from that building's own public listing
pages (AppFolio detail pages, at most 4) or the manager's page of this address, never from the manager's home page
(that would give one manager's generic amenity text to 40 buildings). Run before run_site.py; it skips done buildings."""
import sys, json, re, time, shutil
sys.path.insert(0, '../../aggregator')
from pathlib import Path
import lxml.html
import listing_adapters as LA, listing_adapters_extra as X
from enrich_site import slugify
from common import http_get
import pins
HOME = re.compile(r"^https?://(?:www\.)?(?:millenniummn\.com|millenniummn\.appfolio\.com/listings|livecloseminneapolis\.com/proplisting|matcominc\.com/available-properties|gogopherdinkytown\.com/properties|hartleyproperties\.com|legionprops\.com|hornigcompanies\.com|selainvestments\.com|happyrentalsmn\.com)/?$")
MILL = ["800-university-ave-se", "720-6th-ave-se", "319-8th-st-se", "801-university-ave-se-1br", "818-8th-st-se-1br", "810-8th-st-se-1br", "814-8th-st-se-1br"]
P = {p["name"]: p for p in pins.P}; R = json.load(open('roster_enrich.json')); C = 'cache/listing_pages'; n = k = 0; pages = {}
def portal(u):
    if u not in pages: pages[u] = lxml.html.fromstring(X.HX.fetch(u))
    return pages[u]
for b in R:
    name, w = b["canonical_name"], (b.get("website") or "")
    p = P.get(name); s = slugify(name); rd = Path('raw') / s
    if not (HOME.match(w) or not w.startswith('http')): continue
    L = []
    if p and p["backend"] == "appfolio_units":
        portal_u = (p["params"].get("portal") or p["url"]).rstrip("/"); portal_u = portal_u if portal_u.endswith("/listings") else portal_u + "/listings"
        for c in portal(portal_u).xpath("//div[contains(@class,'listing-item')]"):
            a = c.xpath(".//*[contains(@class,'js-listing-address')]"); h = c.xpath(".//a[contains(@href,'/listings/detail/')]/@href")
            if a and h and X._addr_matches(" ".join(a[0].text_content().split()), p["params"]["address_match"]): L.append(portal_u.split('/listings')[0] + h[0] if h[0].startswith('/') else h[0])
    if 'millennium' in w or (p and 'millenniummn' in p["url"]):
        st = re.sub(r"[^a-z0-9]+", "-", (b["address"].split(",")[0]).lower()).strip("-")
        L += [f"https://millenniummn.com/property/{m}/" for m in MILL if m.startswith(st)]
    L = list(dict.fromkeys(L))[:4]; got = []
    for u in L:
        try: got.append((u, http_get(u, C, timeout=30))); time.sleep(.3)
        except Exception: pass
    if rd.exists(): shutil.rmtree(rd)
    rd.mkdir(parents=True)
    m = {"slug": s, "seed": got[0][0] if got else (w or None), "pages": {}, "platforms": ["appfolio"] if got else [], "status": "ok" if got else "no_website", "seed_rule": "own_listing_pages" if got else "manager_home_only"}
    for i, (u, h) in enumerate(got):
        key = "home" if i == 0 else f"alt{i}"; (rd / f"{key}.html").write_text(h); m["pages"][key] = u
    (rd / "meta.json").write_text(json.dumps(m, indent=1)); n += bool(got); k += not got
    if not got: print("no own page:", name, "|", w)
print("from own listing pages", n, "none", k)
