"""Does the building's own site speak of UW? Plain HTTP, home page + up to 3 neighbourhood/location pages. Ring areas only."""
import json, re, sys
from concurrent.futures import ThreadPoolExecutor
from rrio_lib import D
sys.path.insert(0, str(D.parents[1] / "aggregator"))
from common import is_ils, campus
from webtext import fetch_html, links, to_text
RX = re.compile(r"University of Washington|\bUW\b|UDub|\bU[- ]Dub\b|Husky Stadium|Huskies", re.I)
cfg = campus("washington"); B = json.load(open(D / "cache/base.json")); C = D / "cache/mk"
GENERIC = re.compile(r"facebook|instagram|apartments\.com|zillow|showmetherent|yelp")
def site(b):
    for p in b["rcp"] + b["places"] + b["overture"]:
        w = (p.get("website") or p.get("landlord_website") or "").split(",")[0].strip()
        if w and not is_ils(w, cfg) and not GENERIC.search(w): return w if "://" in w else "https://" + w
def check(k):
    b = B[k]; w = site(b)
    if not w: return k, None
    try: h = fetch_html(w, C, render="never") or ""
    except Exception as e: return k, {"site": w, "err": str(e)[:80]}
    if not h: return k, {"site": w, "err": "no page"}
    hits, pages = [], [(w, h)]
    for u, t in links(h, w):
        if re.search(r"neighbo|location|student|contact|about|area", u + " " + t, re.I) and not re.search(r"\.(pdf|jpg|png)|facebook|google|mailto|tel:", u) and u.split("#")[0] not in [x for x, _ in pages] and len(pages) < 4:
            try: pages.append((u.split("#")[0], fetch_html(u.split("#")[0], C, render="never") or ""))
            except Exception: pass
    for u, x in pages:
        t = to_text(x, u, keep_links=False) if x else ""
        for m in RX.finditer(t): hits.append([u, re.sub(r"\s+", " ", t[max(0, m.start() - 60):m.end() + 60])])
    return k, {"site": w, "hits": hits[:3], "n": len(hits)}
if __name__ == "__main__":
    K = [k for k, b in B.items() if b["hood"] and b["hood"] not in ("University District", "U Village") and (b["units"] >= 20 or b["rcp"] or (not b["rrio"] and b["places"] and (b["places"][0].get("rating_count") or 0) >= 10))]
    out = {}
    with ThreadPoolExecutor(8) as ex:
        for k, r in ex.map(check, K):
            if r: out[k] = r
    json.dump(out, open(D / "cache/marketing.json", "w"), indent=1)
    print("checked", len(K), "with site", len(out), "UW mention", sum(bool(r.get("n")) for r in out.values()), "unread", sum("err" in r for r in out.values()))
