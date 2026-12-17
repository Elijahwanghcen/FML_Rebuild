"""Campus-local step after select_roster: the merge joined small same-street buildings with near-identical names ("122 Pierce" / "128
Pierce", "Sunrise I..VI", "Crestview II / III"). Every hand-listed building (cand_manual.json) gets its own row in roster_ranked.json with its
own name, address, pin and manager page; the parent row loses those aliases. Idempotent (works from roster_ranked.json each run)."""
import copy, json, sys
from pathlib import Path
D = Path(__file__).resolve().parent
sys.path.insert(0, str(D)); sys.path.insert(0, str(D.parents[1] / "aggregator"))
from common import campus, haversine_m, norm_addr
import geo
cfg = campus("penn_state")
R = json.load(open(D / "roster_ranked.json")); M = json.load(open(D / "cand_manual.json"))
key = lambda a: norm_addr((a or '').split(',')[0])
loose = lambda x: x
k = lambda a: key(a) if a and key(a) else None
byaddr = {}
for r in R: byaddr.setdefault(k(r.get("address")), []).append(r)
names = {m["name"]: m for m in M}; new = 0
for m in M:
    own = [r for r in byaddr.get(k(m["address"]), []) if r["canonical_name"] not in names or r["canonical_name"] == m["name"] or k(names[r["canonical_name"]]["address"]) == k(m["address"])]
    own = [r for r in own if not r.get("_claimed")]
    own.sort(key=lambda r: (m["name"] not in [r["canonical_name"]] + r["aliases"], -r["n_records"]))
    if own: r = own[0]
    else:
        par = next((r for r in R if m["name"] in r["aliases"] or r["canonical_name"] == m["name"]), None)
        r = copy.deepcopy(par or R[-1]); new += 1; R.append(r)
        r.update(aliases=[], place_id=None, rating_count=0, sources=[], other_urls=[], n_records=1, source_families=["manual"], reddit_threads=0)
    r["_claimed"] = m["name"]; r["_manual"] = m
other = {n for n in names}
claimed = {r["_claimed"] for r in R if r.get("_claimed")}
R = [r for r in R if r.get("_claimed") or r["canonical_name"] not in claimed]   # unclaimed parent of a split group
for r in R:
    m = r.pop("_manual", None); r.pop("_claimed", None)
    keepn = m["name"] if m else r["canonical_name"]
    mine = k(m["address"]) if m else k(r.get("address"))
    r["aliases"] = [a for a in r["aliases"] if a == keepn or not ((a in other) or (key(a) and loose(key(a)) != mine))]
    if not m: continue
    if r["canonical_name"] != m["name"] and r["canonical_name"] not in other and r["canonical_name"] not in r["aliases"]: r["aliases"].append(r["canonical_name"])
    r["canonical_name"] = r["name"] = m["name"]; r["address"] = m["address"]; r["website"] = m["website"]; r["manager"] = m["manager"]
    if m["name"] not in r["aliases"]: r["aliases"].insert(0, m["name"])
    r["sources"] = sorted(set(r["sources"]) | set(m["sources"])); r["other_urls"] = sorted(set(r.get("other_urls") or []) | {m["website"]})
    pin = (m["lat"], m["lng"]); fp = geo.footprint(cfg, *pin)
    if fp and haversine_m(*pin, fp["lat"], fp["lng"]) > 30: fp = None   # another building; keep the pin
    r["pin_lat"], r["pin_lng"] = pin; r["lat"], r["lng"] = (fp["lat"], fp["lng"]) if fp else pin
    r["coord_method"] = "county_parcel" + ("+footprint_centroid" if fp else ""); r["coord_review"] = False
    r["pin_vs_final_m"] = round(haversine_m(*pin, r["lat"], r["lng"])); r["dist_campus_m"] = round(haversine_m(*cfg["center"], r["lat"], r["lng"]))
    if fp:
        fl = fp["floors"] or (max(1, round(fp["height"] / 3.2)) if fp.get("height") else None)
        r["footprint_m2"], r["floors_est"], r["units_est"] = fp["area_m2"], fl, round(fp["area_m2"] * (fl or 2) * 0.8 / 75) if fp["area_m2"] else None
    r["building_type"] = "co_op" if m["name"]=="Houseasaurus" else "apartment"
for r in R:   # nearest listed area, not the first whose circle holds the pin
    d = sorted((haversine_m(*n["center"], r["lat"], r["lng"]) / n["radius_m"], n["name"]) for n in cfg["neighborhoods"])
    r["neighborhood"] = d[0][1] if d and d[0][0] <= 1.6 else r.get("neighborhood")
(D / "roster_ranked.json").write_text(json.dumps(R, indent=1)); print("rows", len(R), "split out", new)
