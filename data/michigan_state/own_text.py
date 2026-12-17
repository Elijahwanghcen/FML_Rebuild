"""Buildings whose manager has ONE list page for many buildings: raw/<slug>/home.html is rebuilt from this building's own units only
(CCM feed descriptions, MTH AppFolio cards, Hudgins section), so amenities never leak from a sister building."""
import json, re, glob, html, sys; import lxml.html; sys.path.insert(0, "../../aggregator")
from enrich_site import slugify; from listing_adapters_extra import _addr_matches, _t
P = {p["property_name"]: p for p in json.load(open("manager_pins.json"))}
feed = []
for f in glob.glob("cache/mgr/ccm_p[0-9]*.html"):
    h = open(f).read().replace('\\"', '"')
    for b in h.split('<div class="listing">')[1:]:
        g = lambda c: " ".join(html.unescape(re.sub("<[^>]+>", " ", (re.search(rf'{c}">(.*?)</div>', b, re.S) or ["", ""])[1])).split())
        feed.append((g("listingAddress"), g("listingDetails"), g("listingDescription")))
root = lxml.html.fromstring(open("cache/mgr/mth_vac.html").read()); cards = root.xpath("//div[contains(concat(' ',@class,' '),' listing-item ')]")
def write(n, url, parts):
    s = slugify(n); t = list(dict.fromkeys(x for x in parts if x))
    body = "".join(f"<p>{html.escape(x)}</p>" for x in t)
    import pathlib; d = pathlib.Path(f"raw/{s}"); d.mkdir(parents=True, exist_ok=True)
    (d / "home.html").write_text(f"<html><body><h1>{html.escape(n)}</h1>{body}</body></html>")
    (d / "meta.json").write_text(json.dumps({"slug": s, "seed": url, "pages": {"home": url} if t else {}, "platforms": [], "status": "ok" if t else "blocked_or_empty", "note": "own units only (own_text.py)"}, indent=1)); print(n, len(t), sum(map(len, t)))
for n, p in P.items():
    if p["backend"] == "rentmanager_units": write(n, p["url"], [d for a, _, d in feed if a.lower().startswith(p["params"]["address_match"][0].lower() + " ")])
    if p["backend"] == "appfolio_units":
        mine = [c for c in cards if _addr_matches(_t(c.xpath(".//*[contains(@class,'js-listing-address')]")[0]), p["params"]["address_match"])]
        write(n, p["url"], [" ".join(x.text_content().split()) for c in mine for x in c.xpath(".//*[contains(@class,'js-listing-description') or contains(@class,'js-listing-title') or contains(@class,'amenit') or contains(@class,'listing-item__blurb')]")])
t = " ".join(lxml.html.fromstring(open("cache/mgr/hud_apts.html").read()).text_content().split())
for n, a in (("129 Gunson Street Apartments", "129 Gunson"), ("225 Division Street Apartments", "225 Division")): print(a, [m.start() for m in re.finditer(a, t)], len(t))
