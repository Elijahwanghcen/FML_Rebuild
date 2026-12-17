"""UW-only cost-controlled wrapper around aggregator/discover_places.py (same functions, same output cand_places.json).
Why: the shared script runs the full quadtree for every neighbourhood (most OSU neighbourhoods sit inside the core
square) and all 8 text queries x 3 pages per area. Here: quadtree over the core square plus only the neighbourhoods
that reach outside it; the 4 main text queries per area; the 4 rare queries (condos for rent, co-op, private dorm,
apartment complex) once over the core. Discovery stops at DISC_BUDGET so walks/ratings fit in the campus cap ($30 hard stop since 12-15 evening)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "aggregator"))
import discover_places as dp
from common import campus, places_spend, haversine_m

DISC_BUDGET = 11.8
MAIN_Q = ["student apartments", "apartments", "student housing"]
RARE_Q = ["condos for rent", "housing co-op", "private dormitory", "apartment complex"]
dp.BUDGET = DISC_BUDGET
_post = dp.places_post
CACHED_ONLY = [False]
def post(cfg, endpoint, body, fm):
    import hashlib
    key = hashlib.sha1((endpoint + json.dumps(body, sort_keys=True) + fm).encode()).hexdigest()[:20]
    if CACHED_ONLY[0] and not (cfg["dir"] / "cache" / "places" / f"{key}.json").exists(): return {}
    return _post(cfg, endpoint, body, fm)
dp.places_post = post


def outside_core(cfg, nb):
    c, h = cfg["center"], cfg["core_radius_m"]
    dn = haversine_m(c[0], c[1], nb["center"][0], c[1]) + nb["radius_m"]
    de = haversine_m(c[0], c[1], c[0], nb["center"][1]) + nb["radius_m"]
    return dn > h or de > h


def main():
    cfg = campus("washington")
    out = {}
    c = cfg["center"]
    dp.nearby(cfg, c[0], c[1], cfg["core_radius_m"], out)
    print("core nearby", len(out), f"${places_spend(cfg):.2f}", flush=True)
    for nb in cfg["neighborhoods"]:
        if outside_core(cfg, nb):
            if nb["name"] == "Capitol Hill":   # dense; the grid stopped at the cap, keep only what is already cached
                CACHED_ONLY[0] = True
            dp.nearby(cfg, nb["center"][0], nb["center"][1], 550 if nb["name"] == "Capitol Hill" else nb["radius_m"], out)
            print("nearby", nb["name"], len(out), f"${places_spend(cfg):.2f}", flush=True)
    CACHED_ONLY[0] = False
    n_near = len(out)
    areas = [{"name": cfg["short"][-1], "center": c, "radius_m": cfg["core_radius_m"]}] + cfg["neighborhoods"]
    for a in areas:
        for q in (MAIN_Q + RARE_Q if a is areas[0] else ["student apartments"]):
            dp.text(cfg, f"{q} near {a['name']} {cfg['city']} {cfg['state']}", a["center"], a["radius_m"] * 1.3, out)
        print("text", a["name"], len(out), f"${places_spend(cfg):.2f}", flush=True)
    rows = []
    for p in out.values():
        loc = p.get("location", {})
        rows.append({"place_id": p["id"], "name": p.get("displayName", {}).get("text"),
                     "address": p.get("formattedAddress"), "lat": loc.get("latitude"),
                     "lng": loc.get("longitude"), "types": p.get("types", []),
                     "primary_type": p.get("primaryType"), "website": p.get("websiteUri"),
                     "rating_count": p.get("userRatingCount"), "status": p.get("businessStatus"),
                     "dist_m": round(haversine_m(c[0], c[1], loc.get("latitude", 0), loc.get("longitude", 0))),
                     "sources": sorted(p["_src"])})
    (cfg["dir"] / "cand_places.json").write_text(json.dumps(rows, indent=1))
    print(f"nearby={n_near} total={len(rows)} est_spend=${places_spend(cfg):.2f}")


if __name__ == "__main__":
    main()
