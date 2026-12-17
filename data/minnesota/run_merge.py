"""UMN-only merge: the shared clusterer joins different street numbers ("400 4th St SE" ~ "401 4th St SE", "Station on Washington" ~
"700 on Washington") because half of this roster is named by address. Here two rows merge only on the same place_id, the same
street address (quadrant normalised), or the same name when one of them has no address. Hand aliases live in resolutions.json."""
import re, sys
from collections import defaultdict
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator"))
import merge_candidates as M
from common import norm_name, norm_addr, street_number, name_sim, haversine_m
import norm_addrs
def key(a):
    """normalised street address + quadrant (norm_addr drops it, and 515 15th Ave S is not 515 15th Ave SE)"""
    a = norm_addrs.fix(a or ""); k = norm_addr(a)
    if not street_number(k): return ""
    q = re.search(r"\b(?:St|Street|Ave|Avenue|Pl|Place|Blvd|Dr|Ter|Terr|Terrace|Rd|Road|Ct)\.?\s+(SE|NE)\b", a, re.I)
    return k + (" " + q[1].lower() if q else "")
LIC = {key(x["address"]): (x["lat"], x["lng"]) for x in __import__("json").loads((D / "cand_manual.json").read_text())}
def cluster(cfg, rows):
    for r in rows:   # the city's licence point beats a PM-site pin (city centroid / wrong quadrant)
        pt = LIC.get(key(r.get("address")))
        if pt and haversine_m(r["lat"], r["lng"], *pt) > 150: r["lat"], r["lng"] = pt
    cw = set(cfg["city_words"]); par = list(range(len(rows)))
    def f(i):
        while par[i] != i: i = par[i]
        return i
    by = defaultdict(list)
    for i, r in enumerate(rows):
        r["_n"] = norm_name(r["name"], cw); r["_a"] = key(r.get("address")) or key(r["name"])
        if r["_a"]: by["a" + r["_a"]].append(i)
        if r.get("place_id"): by["p" + r["place_id"]].append(i)
    for g in by.values():
        for j in g[1:]:
            far = 6000 if re.search(r"\b(se|ne)\b", rows[j]["_a"]) else 400   # SE/NE street addresses are unique in Minneapolis; PM-site pins can be city centroids
            if haversine_m(rows[g[0]]["lat"], rows[g[0]]["lng"], rows[j]["lat"], rows[j]["lng"]) < far: par[f(j)] = f(g[0])
    for i, a in enumerate(rows):
        if a["_a"]: continue
        for j, b in enumerate(rows):
            if i != j and haversine_m(a["lat"], a["lng"], b["lat"], b["lng"]) < 250 and name_sim(a["_n"], b["_n"]) >= 92: par[f(i)] = f(j); break
    out = defaultdict(list)
    for i, r in enumerate(rows): out[f(i)].append(r)
    return list(out.values())
M.cluster = cluster
if __name__ == "__main__":
    M.main("minnesota")
    import json; p = D / "roster_merged.json"; R = json.loads(p.read_text()); n_of = {}
    for b in sorted(R, key=lambda b: (-b["rating_count"], -len(b["source_families"]))):   # resolutions match by name, so every name must occur once
        n = b["canonical_name"]; n_of[n] = n_of.get(n, 0) + 1
        if n_of[n] > 1: b["canonical_name"] = b["name"] = f"{n} @ {str(b.get('address') or b['pin_lat']).split(',')[0]} #{n_of[n]}"; b["aliases"] = [n] + b["aliases"]
    import gen_resolutions as G   # buildings kept by hand review survive select_roster's named-area filter; the two downtown ones Elijah dropped stay ranked so their reason is on record
    for b in R:
        if not b["neighborhood"] and (key(b.get("address")) in G.KM or b["canonical_name"] in G.RESCUE or b["canonical_name"] in ("4th & Park", "240 Park Avenue")) and "manual" not in b["source_families"]: b["source_families"].append("manual")
    p.write_text(json.dumps(R, indent=1))
