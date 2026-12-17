"""FIU cost-controlled wrapper around aggregator/discover_places.py (same functions, same output).
Quadtree over core + neighbourhoods reaching outside it (min cell raised to 150 m), few text queries, unit-level
(subpremise) results dropped and paging stopped when a page is mostly units. Discovery cap DISC_BUDGET."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "aggregator"))
import discover_places as dp
from common import campus, places_spend, haversine_m, offset, places_post
DISC_BUDGET = 13.0
dp.BUDGET = DISC_BUDGET; dp.MIN_HALF = 150
UNITS = [0]
def is_unit(p): return "subpremise" in (p.get("types") or [])
def text(cfg, q, c, r, out):
    lo, hi = offset(*c, -r, -r), offset(*c, r, r)
    body = {"textQuery": q, "pageSize": 20, "locationRestriction": {"rectangle": {"low": {"latitude": lo[0], "longitude": lo[1]}, "high": {"latitude": hi[0], "longitude": hi[1]}}}}
    for _ in range(3):
        if places_spend(cfg) > DISC_BUDGET: raise SystemExit("discovery budget reached")
        r_ = places_post(cfg, "searchText", body, dp.FM + ",nextPageToken"); ps = r_.get("places", [])
        new = 0; u = sum(map(is_unit, ps)); UNITS[0] += u
        for p in ps:
            if is_unit(p): continue
            new += p["id"] not in out
            out.setdefault(p["id"], {**p, "_src": set()})["_src"].add("places_text:" + q.split(" near ")[0])
        tok = r_.get("nextPageToken")
        if not tok or u > 8 or new == 0: break
        body = {**body, "pageToken": tok}
def main():
    cfg = campus("fiu"); c = cfg["center"]; out = {}
    areas = [{"name": "FIU", "center": c, "radius_m": cfg["core_radius_m"]}] + cfg["neighborhoods"]
    for a in areas:
        if a["name"].startswith("University City"): continue
        dp.nearby(cfg, a["center"][0], a["center"][1], a["radius_m"], out); print("nearby", a["name"], len(out), f"${places_spend(cfg):.2f}", flush=True)
    for a in areas:
        for q in ["apartment complex", "student housing"] + (["student apartments", "private dormitory", "condos for rent"] if a is areas[0] or a["name"].startswith("University City") else []):
            text(cfg, f"{q} near {a['name']} Miami FL", a["center"], a["radius_m"] * 1.15, out)
        print("text", a["name"], len(out), f"${places_spend(cfg):.2f}", flush=True)
    rows = []
    for p in out.values():
        if is_unit(p): continue
        l = p.get("location", {})
        rows.append({"place_id": p["id"], "name": p.get("displayName", {}).get("text"), "address": p.get("formattedAddress"), "lat": l.get("latitude"), "lng": l.get("longitude"),
                     "types": p.get("types", []), "primary_type": p.get("primaryType"), "website": p.get("websiteUri"), "rating_count": p.get("userRatingCount"), "status": p.get("businessStatus"),
                     "dist_m": round(haversine_m(*c, l.get("latitude", 0), l.get("longitude", 0))), "sources": sorted(p["_src"])})
    (cfg["dir"] / "cand_places.json").write_text(json.dumps(rows, indent=1))
    print("total", len(rows), "units skipped", UNITS[0], f"${places_spend(cfg):.2f}")
main()
