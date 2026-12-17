"""Washington roster: registered rentals + county apartment records + Google + Overture + UW directory + manager evidence, joined by street address.
Writes roster_merged.json (schema of merge_candidates), resolutions.json (every drop with its reason), small_unsourced.json. Rule: STATUS.md."""
import json, re, sys
from collections import Counter, defaultdict
from urllib.parse import urlparse
from base import D, key, fix, hav, hood
from evidence import feeds, AE
from common import campus, is_ils, haversine_m, norm_name
from merge_candidates import kind_of
from decisions import MERGE, REJECT, NAME, TYPE, SITE, HOLD, RING_EXTRA, ADDR, ALIAS_DROP, UNITS, ALIAS_ADD
cfg = campus("washington"); B = json.load(open(D / "cache/base.json")); F = feeds(); MK = json.load(open(D / "cache/marketing.json")); C0 = cfg["center"]
RED = json.load(open(D / "reddit_ties.json")) if (D / "reddit_ties.json").exists() else {}
ROOS, NGT = (47.6768, -122.3160), (47.7020, -122.3283)
MGR = json.load(open(D / "cache/mgr_names.json")) if (D / "cache/mgr_names.json").exists() else {}
BAD = re.compile(r"facebook|instagram|showmetherent|(?:^|[/.])apartments\.com|zillow|yelp|google\.|seattle\.gov|heightsseafood|fsh\.stanford|seattlehousing|linktr|avaudistrict|williamskastner|maestrodigital|wikipedia|qn\.tripalink|marriott|hfs\.", re.I)
# the county file fills buildings the registration list lacks
for x in json.load(open(D / "cache/kc_not_rrio.json")):
    hit = next((b for b in B.values() if not b["rrio"] and any(key(p.get("address") or "") == x["key"] for p in b["places"] + b["rcp"] + b["overture"])), None)
    lat, lng = (x["lat"], x["lng"]) if x["lat"] else ((hit["lat"], hit["lng"]) if hit else (None, None))
    if lat is None:
        g = __import__("geo").geocode(cfg, re.sub(r"\bNE\b", "Northeast", x["address"], count=1)); lat, lng = g or (None, None)
    if lat is None: continue
    h = hood(lat, lng)
    if h not in ("University District", "U Village"): continue
    b = B.setdefault(x["key"], {"key": x["key"], "lat": lat, "lng": lng, "units": x["units"], "rrio": [], "names": [], "kc": [], "places": [], "overture": [], "rcp": [], "hood": h, "address": x["address"]})
    if not b["rrio"]: b["units"] = max(b["units"], x["units"]); b["kc"] = [[x["name"], x["units"], x["yr"], x["parcel"]]]; b["address"] = x["address"]
# fold unregistered Google / directory rows into one record per street address
for k, b in list(B.items()):
    if k.startswith("?"):
        a = key(b.get("address") or ""); t = B.get(a)
        if a and t is b: continue
        if a and t and (hav(b["lat"], b["lng"], t["lat"], t["lng"]) < 600 or not b["lat"]):
            for f in ("places", "overture", "rcp"): t[f] += b[f]
            del B[k]
        elif a and not t: b["key"] = a; B[a] = b; del B[k]
for k, b in B.items(): b["key"] = k
for main, others in MERGE.items():
    if main not in B: print("MERGE main missing", main); continue
    for o in others:
        if o not in B: print("MERGE part missing", o); continue
        p = B.pop(o); m = B[main]; m.setdefault("also", []).append(p.get("address")); m["units"] += p["units"]
        for f in ("rrio", "names", "kc", "places", "overture", "rcp"): m[f] += p[f]
        F[main] = F.get(main, []) + F.get(o, []); AE.setdefault(main, {}).update({d: v for d, v in AE.get(o, {}).items() if d not in AE.get(main, {})})
for k, addr_ in (("4749 16 ave ne", "4749 16th Ave NE"), ("1115 ne 52 st", "1115 NE 52nd St"), ("4549 20 ave ne", "4549 20th Ave NE")):   # known only from a manager's vacancy feed
    if k not in B:
        g = __import__("geo").geocode(cfg, addr_) or {"1115 ne 52 st": (47.666383, -122.316098)}.get(k)   # Census geocoder, street range
        if g: B[k] = {"key": k, "lat": g[0], "lng": g[1], "units": 0, "rrio": [], "names": [], "kc": [], "places": [], "overture": [], "rcp": [], "hood": hood(*g), "address": addr_}
        else: print("no geocode", k)
for t, a, kk in (("4538 18 ave ne", "4542 18TH AVE NE", "4542 18 ave ne"), ("4708 22 ave ne", "4704 22ND AVE NE", "4704 22 ave ne"), ("5217 university way ne", "5219 UNIVERSITY WAY NE", "5219 university way ne")):   # a second street number in the manager's ads; the ad text or the unit count names the first building
    B[t].setdefault("also", []).append(a); F[t] = F.get(t, []) + F.pop(kk, []); AE.setdefault(t, {}).update({d: v for d, v in AE.pop(kk, {}).items() if d not in AE.get(t, {})})
for k, u in UNITS.items():
    if k in B: B[k]["units"] = u
for a, t in (("4337 8 ave ne", "4327 8 ave ne"), ("4317 8 ave ne", "4327 8 ave ne"), ("2255 ne 53 st", "2257 ne 53 st"), ("5214 ravenna ave ne", "2257 ne 53 st"), ("4513 university way", "4513 university way ne")):   # other street numbers of one complex
    F[t] = F.get(t, []) + F.pop(a, [])
for k in NAME:
    if k not in B: print("NAME key missing", k)
def sites(b):
    out = []
    for p in b["rcp"] + b["places"] + b["overture"]:
        for w in re.split(r",\s*", (p.get("landlord_website") or p.get("website") or "")):
            w = w.strip()
            if w and "." in w and not is_ils(w if "://" in w else "https://" + w, cfg) and not BAD.search(w): out.append(re.sub(r"[?#].*$", "", w if "://" in w else "https://" + w))
    for d, (u, raw, n) in sorted(AE.get(b["key"], {}).items(), key=lambda kv: kv[1][2]):
        if n <= 4: out.append(u)
    return list(dict.fromkeys(out))
def tie(b):
    k, u, h = b["key"], b["units"], b["hood"]
    if b["rcp"]: return "UW off-campus housing directory"
    if k in RED: return "Reddit: " + RED[k]
    if k in RING_EXTRA: return RING_EXTRA[k]
    m = MK.get(k) or {}
    hits = [x for x in m.get("hits", []) if not re.search(r"mascots|UW Medic|UW Northwest|School of Nursing|NEAR UW CAREERS|native orig|img: UW Sign|Northwest Hospital|Medical Center", x[1])]
    if u >= 20 and hits and "redsidepartners" not in m["site"] and "redsidepartners.com/" != re.sub(r"https?://(www\.)?", "", m["site"]): return "own site names UW: " + hits[0][1][:110]
    if h == "Roosevelt" and u >= 20 and hav(b["lat"], b["lng"], *ROOS) <= 800: return "20+ units within 10 min walk of Roosevelt Link station (one stop)"
    if h == "Northgate" and u >= 50 and hav(b["lat"], b["lng"], *NGT) <= 800: return "50+ units within 10 min walk of Northgate Link station (two stops)"
rows, res, small, out_ring = [], [], [], []
LL = re.compile(r"\b(llc|l\.l\.c|inc|investments?|cheung|units?|condo complex|lp)\b|\d{4,}.*seattle", re.I)
for k, b in B.items():
    core = b["hood"] in ("University District", "U Village"); ev, fd, S = AE.get(k, {}), F.get(k, []), sites(b)
    named = [p["name"] for p in sorted(b["rcp"], key=lambda p: 0) if not re.match(r"^\d", p["name"])] + [p["name"] for p in sorted(b["places"], key=lambda p: -(p.get("rating_count") or 0))]
    county = any(c[1] >= 5 for c in b["kc"]); t = None
    if k not in REJECT:
        if core:
            if b["units"] < 5 and not (b["kc"] or b["rrio"]) and k not in NAME and k not in SITE and k not in HOLD: continue
            if not (b["units"] >= 5 or k in HOLD or k in NAME or k in SITE or k in RING_EXTRA): continue
            if b["units"] < 10 and not S and not ev and not fd and k not in NAME and k not in RING_EXTRA:
                small.append({"address": b["address"], "units": b["units"], "name": (b["names"] or [None])[0], "county": [c[0] for c in b["kc"]][:1], "reason": "5-9 units, no site, manager page, vacancy feed or directory row found with free sources (not searched on the web)"}); continue
            if not county and not S and not ev and not fd and k not in NAME:
                small.append({"address": b["address"], "units": b["units"], "name": (b["names"] or [None])[0], "county": [], "reason": "registered rooms with no apartment record, site or manager page: rooming, Greek or faith house"}); continue
            t = "University District"
        else:
            if not b["hood"] and k not in RING_EXTRA: continue
            t = tie(b)
            if not t:
                if b["units"] >= 50: out_ring.append({"address": b["address"], "units": b["units"], "name": (named or b["names"] or [None])[0], "area": b["hood"]})
                continue
    elif not (b["hood"] or k in RING_EXTRA): continue
    addr = ADDR.get(k) or fix(b["address"]).split(",")[0]
    addr = re.sub(r"\b([A-Z]{3,})\b", lambda m: m[1] if m[1] in ("NE",) else m[1].title(), addr); addr = re.sub(r"(\d+)(ST|ND|RD|TH)\b", lambda m: m[1] + m[2].lower(), addr); addr = re.sub(r"(\d{3,5}) [A-C] ", r"\1 ", addr)
    z = next((m[0] for p in b["places"] + b["rcp"] for m in [re.search(r"\b98\d{3}\b", p.get("address") or "")] if m), None) or {"Northgate": "98125", "Capitol Hill": "98102", "Eastlake": "98102", "Wallingford": "98103", "Roosevelt": "98115", "Ravenna": "98115"}.get(b["hood"], "98105")
    rn = [re.sub(r"\s+", " ", n).strip() for n in b["names"] if not LL.search(n)]
    nm = NAME.get(k) or (named or rn or [addr])[0]; nm = re.sub(r"\s*@ ?U-?District.*$|^aPodment Suites at (.*)$", lambda m: (m[1] + " aPodments") if m.lastindex else "", nm).strip('" ')
    if nm == nm.upper() and re.search("[A-Z]{5}", nm): nm = nm.title()
    nm = re.sub(r"\b(ST|PL|AVE|WAY)\b", lambda m: m[1].title(), nm); nm = re.sub(r"\bApts?\b\.?", "Apartments", nm)
    al = [a for a in dict.fromkeys(named + rn) if norm_name(a) != norm_name(nm) and a not in ALIAS_DROP and not re.match(r"^\d+$", a)]
    al += [a for a in ALIAS_ADD.get(k, []) if a not in al and norm_name(a) != norm_name(nm)]
    w = SITE.get(k, (S or [None])[0])
    fam = [f for f, v in (("manual", b["rrio"] or b["kc"]), ("places", b["places"]), ("overture", b["overture"]), ("rcp", b["rcp"]), ("pm", ev or fd)) if v]
    r = {"canonical_name": nm, "name": nm, "aliases": al, "address": f"{addr}, Seattle, WA {z}", "lat": b["lat"], "lng": b["lng"], "pin_lat": b["lat"], "pin_lng": b["lng"],
         "building_type": TYPE.get(k) or ("student_housing" if b["rcp"] and any("student" in (p["name"] or "").lower() for p in b["places"] + b["rcp"]) else "apartment"), "neighborhood": b["hood"] or "Other", "dist_campus_m": round(haversine_m(*C0, b["lat"], b["lng"])),
         "place_id": None, "rating_count": max([p.get("rating_count") or 0 for p in b["places"]] or [0]), "website": w, "other_urls": [x for x in S if x != w][:6], "manager": None, "source_families": fam or ["manual"],
         "sources": sorted({{"manual": "seattle_rrio" if b["rrio"] else "king_county_assessor", "places": "google_places", "overture": "overture_places", "rcp": "uw_directory", "pm": "manager_site"}[f] for f in fam}), "n_records": 1, "needs_review": False,
         "units_known": b["units"] or None, "units_source": "Seattle RRIO registration" if b["rrio"] else ("King County assessor" if b["kc"] else None), "year_built": next((c[2] for c in b["kc"] if c[2] not in ("0", "")), None), "student_tie": t, "street_key": k, "also_addresses": b.get("also") or [],
         "feeds": sorted({x[0] for x in fd}), "feed_rows_today": len(fd), "manager_pages": {d: v[0] for d, v in ev.items()}}
    rows.append(r)
seen = Counter()
for r in rows:
    seen[r["canonical_name"].lower()] += 1
for r in rows:
    if seen[r["canonical_name"].lower()] > 1: r["aliases"] = [r["canonical_name"]] + r["aliases"]; r["canonical_name"] = r["name"] = f'{r["canonical_name"]} ({r["address"].split(",")[0]})'
for r in rows:
    k = r["street_key"]; e = {"original_name": r["canonical_name"], "address": r["address"], "checked_at": "2026-12-15"}
    if k in REJECT: res.append(dict(e, status="REJECT_PROPERTY_ROW", reason=REJECT[k]))
    else:
        e.update(status="KEEP", reason=r["student_tie"])
        if r["website"]: e["website_url"] = r["website"]
        if k in HOLD: e["publish_hold"] = HOLD[k]
        elif not r["website"] and not r["manager_pages"] and not r["feeds"]: e["publish_hold"] = "not_searched: no site, manager page or feed found with free sources; web search still open"
        res.append(e)
rows.sort(key=lambda r: r["dist_campus_m"])
json.dump(rows, open(D / "roster_merged.json", "w"), indent=1); json.dump({"resolutions": res}, open(D / "resolutions.json", "w"), indent=1)
json.dump(small, open(D / "small_unsourced.json", "w"), indent=1); json.dump(out_ring, open(D / "ring_no_tie.json", "w"), indent=1)
K = [r for r in rows if r["street_key"] not in REJECT]
print("rows", len(rows), "keep", len(K), "reject", len(rows) - len(K), "small/unsourced", len(small), "ring 50+ without tie", len(out_ring)); print(Counter(r["neighborhood"] for r in K)); print("with site", sum(bool(r["website"]) for r in K), "feed", sum(bool(r["feeds"]) for r in K), "hold", sum("publish_hold" in r for r in res))
