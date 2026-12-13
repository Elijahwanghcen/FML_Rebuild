"""Export a profile campus's walks and Google ratings for the site: rate-my-rent shared/campus-places/<campus>.json.

Input: data/<slug>/private/site_buildings.json (the site's own buildings: objectID, site_id, canonical_name, _geoloc,
from search_buildings) and the places_enrich.py outputs for it (places_enrich.json, site_walk_tables.json from
--site-tables). Output keys, as worker/campus-catalog.ts reads them:

  walkMiles   miles by pin "lat.toFixed(4),lng.toFixed(4)". The site places a building at its PUBLISHED map pin
              (reference/campus-map-locations.json, or the profile's own pin), which for 41 of A&M's 147 buildings
              differed from search_buildings' (2026-12-13), so each building is keyed by every pin it may be shown at.
  walkRoutes  [polyline, miles, minutes, destLat, destLng] by building name (the site also falls back to this by name).
  ratings     [rating, count] by building name.

  python3 campus_places_export.py texas_am ~/rate-my-rent-worktree   # -> <repo>/shared/campus-places/<rmr_campus>.json
"""
import argparse, json
from pathlib import Path
from common import campus


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("campus")
    ap.add_argument("rmr_repo", help="a rate-my-rent checkout (reads reference/campus-map-locations.json, writes shared/)")
    a = ap.parse_args()
    cfg = campus(a.campus)
    rmr_id = cfg.get("rmr_campus") or a.campus.replace("_", "-")
    priv = cfg["dir"] / "private"
    sites = json.loads((priv / "site_buildings.json").read_text())
    pe = json.loads((priv / "places_enrich.json").read_text())
    tab = json.loads((priv / "site_walk_tables.json").read_text())
    repo = Path(a.rmr_repo).expanduser()
    reviewed = {}
    ref = repo / "reference" / "campus-map-locations.json"
    if ref.exists():
        for p in json.loads(ref.read_text())["properties"]:
            if rmr_id in p["campusIds"]:
                for bid in p["buildingIds"]:
                    reviewed[bid] = (p["lat"], p["lng"])
    key = lambda lat, lng: f"{lat:.4f},{lng:.4f}"
    walk_miles, ratings, extra = {}, {}, 0
    for s in sites:
        route = tab["Wgm"].get(s["canonical_name"])
        miles = route[1] if route else tab["Wg"].get(key(s["_geoloc"]["lat"], s["_geoloc"]["lng"]))
        if miles is not None:
            walk_miles[key(s["_geoloc"]["lat"], s["_geoloc"]["lng"])] = miles
            if s.get("site_id") in reviewed:
                k = key(*reviewed[s["site_id"]])
                extra += k not in walk_miles
                walk_miles.setdefault(k, miles)
        r = pe.get(s["objectID"]) or {}
        if r.get("google_rating"):
            ratings[s["canonical_name"]] = [r["google_rating"], r.get("google_rating_count") or 0]
    out = {"_source": f"FML_Rebuild aggregator/places_enrich.py {a.campus} --site-tables + campus_places_export.py: Google "
                      f"Routes walks to the nearest edge of campuses/{a.campus}.json walk_target, Place Details / Text "
                      f"Search ratings",
           "walkMiles": dict(sorted(walk_miles.items())), "walkRoutes": dict(sorted(tab["Wgm"].items())),
           "ratings": dict(sorted(ratings.items()))}
    dest = repo / "shared" / "campus-places" / f"{rmr_id}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=0, separators=(",", ":")))
    print(f"{len(sites)} buildings: {len(walk_miles)} pins ({extra} from reviewed map locations), "
          f"{len(out['walkRoutes'])} routes, {len(ratings)} ratings -> {dest}")


if __name__ == "__main__":
    main()
