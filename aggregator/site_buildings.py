"""The site's own buildings for a profile campus -> data/<slug>/private/site_buildings.json, the input of
places_enrich.py --site-tables and campus_places_export.py (walks and ratings are looked up on the site by these names
and pins, so they come from the site, not from the roster).

Save the RMR MCP's search_buildings(campus=<rmr id>, limit=200) result to a file first (an agent tool call), then:

  python3 site_buildings.py texas_am /path/to/search_buildings.json

Each building gets the roster's google_place_id when its name or an alias matches (one Place Details call instead of a
text search). A building whose site pin is wrong can be given "walk_from": {"lat", "lng"} by hand (Ever College
Station, 2026-12-13); fix the pin on the site with update_building too.
"""
import argparse, json, re
from common import campus


def norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower().replace("apartments", "").replace("apartment", ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("campus")
    ap.add_argument("search_result")
    a = ap.parse_args()
    cfg = campus(a.campus)
    site = json.load(open(a.search_result))["buildings"]
    roster = json.loads((cfg["dir"] / "out" / "buildings.json").read_text())
    by_name = {}
    for r in roster:
        for n in [r["canonical_name"]] + (r.get("aliases") or []):
            by_name.setdefault(norm(n), r)
    ids_f = cfg["dir"] / "publish" / "rmr_ids.json"
    by_site = {v: k for k, v in json.loads(ids_f.read_text()).items()} if ids_f.exists() else {}
    by_oid = {r["objectID"]: r for r in roster}
    pf = cfg["dir"] / "private" / "place_ids.json"          # Google place ids, gitignored (build_json writes it)
    pids = json.loads(pf.read_text()) if pf.exists() else {}
    out_f = cfg["dir"] / "private" / "site_buildings.json"
    keep = {x["site_id"]: x for x in json.loads(out_f.read_text())} if out_f.exists() else {}
    out = []
    for x in site:
        if x.get("lat") is None:
            continue
        r = by_oid.get(by_site.get(x["id"])) or by_name.get(norm(x["name"])) or \
            next((by_name[norm(n)] for n in x.get("aliases") or [] if norm(n) in by_name), None)
        rec = {"objectID": x["slug"], "site_id": x["id"], "canonical_name": x["name"],
               "address": (x.get("profile") or {}).get("address"), "_geoloc": {"lat": x["lat"], "lng": x["lng"]},
               "place_id": (r or {}).get("google_place_id") or pids.get((r or {}).get("objectID")), "roster_id": (r or {}).get("objectID")}
        if keep.get(x["id"], {}).get("walk_from"):
            rec["walk_from"] = keep[x["id"]]["walk_from"]   # a hand correction survives a rebuild
        out.append(rec)
    out_f.parent.mkdir(exist_ok=True)
    out_f.write_text(json.dumps(out, indent=1))
    print(f"{len(out)} site buildings ({sum(1 for o in out if o['place_id'])} with a Google place id, "
          f"{sum(1 for o in out if not o['roster_id'])} not in the roster) -> {out_f}")


if __name__ == "__main__":
    main()
