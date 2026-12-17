"""Own page of a building on its manager's site: try the manager's URL patterns, accept when the page prints the street number + street. -> cache/slug_pages.json"""
import json, re, urllib.request, concurrent.futures as cf
from base import D
H = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131 Safari/537.36"}
PAT = {"redsidepartners.com": "https://www.redsidepartners.com/property/{s}/", "peaklivingps.com": "https://peaklivingps.com/{s}", "uw-housing.com": "https://uw-housing.com/property/{s}", "incityinc.com": "https://www.incityinc.com/u-district/{s}",
       "apodment.com": "https://apodment.com/properties/{s}", "cohorealestate.com": "https://cohorealestate.com/property/{s}/", "206pm.com": "https://www.206pm.com/{s}", "apexpnw.com": "https://www.apexpnw.com/property-page-template/{s}", "northwestapartments.com": "https://www.northwestapartments.com/{s}",
       "wallspropertymanagement.com": "https://wallspropertymanagement.com/property/{s}", "cornellandassociates.com": "https://www.cornellandassociates.com/university/{s}", "guidepm.com": "https://www.guidepm.com/{s}", "nobleplaces.com": "https://nobleplaces.com/apartments/{s}.html", "arboreal.management": "https://www.arboreal.management/properties/{s}"}
FEED = {"redside": "redsidepartners.com", "peaklivingps": "peaklivingps.com", "trimarkprop": "uw-housing.com", "incitypropertyholdings": "incityinc.com", "arboreal": "apodment.com", "twozerosixpm": "206pm.com", "apexpropnorthwest": "apexpnw.com", "northwest": "northwestapartments.com", "wallspropmgmt": "wallspropertymanagement.com", "cornellandassociates": "cornellandassociates.com", "guidemanagement": "guidepm.com"}
ALSO = {"udistrict.apartments": "cohorealestate.com"}
def get(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=20) as r: return r.geturl(), r.read(900000).decode("utf8", "replace")
    except Exception: return None, ""
def one(b):
    a = b["address"].split(",")[0]; num = a.split()[0]; st = re.search(r"\d+(?=st|nd|rd|th)|[A-Za-z]{5,}", a.split(" ", 1)[1], re.I); st = st[0] if st else a.split()[1]
    doms = [re.sub(r"https?://(www\.)?", "", w).split("/")[0] for w in [b["website"] or ""]] + [FEED.get(f) for f in b["feeds"]] + [re.sub("^www\\.", "", d) for d in b["manager_pages"]]
    for d in dict.fromkeys(ALSO.get(d, d) for d in doms if d):
        if d not in PAT: continue
        for n in dict.fromkeys([b["canonical_name"], *b["aliases"]]):
            w = re.sub(r"\(.*?\)|aPodments?", "", n); w = re.sub(r"[^a-z0-9]+", "-", w.lower().replace("&", "and")).strip("-"); c = re.sub(r"-?(apartments?|apts?|the|studios?)-?", "-", w).strip("-")
            for s in dict.fromkeys([w, c, c + "-apartments", "the-" + c, c + "-"]):
                u, t = get(PAT[d].format(s=s)); x = re.sub(r"<[^>]+>|&nbsp;|\s+", " ", t)
                if u and re.search(rf"\b{num}\b.{{0,14}}{st}", x, re.I): return b["street_key"], u
    return b["street_key"], None
if __name__ == "__main__":
    R = [b for b in json.load(open(D / "roster_enrich.json")) if not b["website"] or len([x for x in re.sub(r"https?://", "", b["website"]).split("/") if x]) < 2 or "vacanc" in b["website"]]
    with cf.ThreadPoolExecutor(4) as ex: out = dict(ex.map(one, R))
    (D / "cache/slug_pages.json").write_text(json.dumps(out, indent=1)); n = {b["street_key"]: b["canonical_name"] for b in R}
    for k, u in out.items():
        if u: print(n[k], "|", u)
    print(len(R))
