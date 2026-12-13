"""Research a campus's walk geofence (campuses/<slug>.json "walk_target") from OpenStreetMap.

"Walk to campus" is measured to the nearest edge of the main campus, as students mean it: UT is the box of MLK, San
Jacinto, Dean Keeton and Guadalupe; A&M the quadrilateral of University Dr, Texas Ave, George Bush Dr and Wellborn Rd.
Satellite campuses, research parks and athletics land across a highway are not "campus" (A&M West Campus, UT's Pickle).

Step 1, research (no writes): the university's OSM outline and the named major roads along its edge.

  python3 campus_geofence.py texas_am --suggest

Pick the 3-6 streets that wrap the MAIN campus (check the outline against the campus map on the university's own site:
the core of classroom buildings, not the whole landholding). Step 2, build the polygon from those streets in order
around the campus; each corner is where consecutive streets meet (their shared OSM node; for a grade-separated
crossing, the midpoint of their closest approach). It reports how far the real roads bend from the straight edges.

  python3 campus_geofence.py texas_am --streets "University Drive|University Drive East" "Texas Avenue South" \\
      "George Bush Drive" "Wellborn Road" [--write]

Each street argument can list OSM name variants with "|". --write puts the polygon in campuses/<slug>.json.
Overpass (openstreetmap.org data, ODbL) is queried with a generic client name; nothing about the user is sent.
"""
import argparse, json, math, sys, time, urllib.parse, urllib.request
from pathlib import Path
from common import campus, ROOT

ENDPOINTS = ["https://overpass-api.de/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
             "https://overpass.kumi.systems/api/interpreter"]


def overpass(q):
    last = None
    for ep in ENDPOINTS * 3:   # public mirrors 502/504 under load (2026-12-13): go round them three times
        try:
            req = urllib.request.Request(ep, data=urllib.parse.urlencode({"data": q}).encode(),
                                         headers={"User-Agent": "fml-rebuild-campus-research/1.0"})
            d = json.loads(urllib.request.urlopen(req, timeout=150).read())
            if d.get("elements") is not None:
                return d["elements"]
        except Exception as e:  # noqa: BLE001  (try the next mirror)
            last = e
            time.sleep(10)
    sys.exit(f"Overpass failed on every mirror: {last}")


def m_between(a, b):
    k = math.cos(math.radians((a[0] + b[0]) / 2))
    return math.hypot((a[0] - b[0]) * 110574, (a[1] - b[1]) * 111320 * k)


def bbox(cfg, r_m):
    lat, lng = cfg["center"]
    dlat, dlng = r_m / 110574, r_m / (111320 * math.cos(math.radians(lat)))
    return f"{lat - dlat:.5f},{lng - dlng:.5f},{lat + dlat:.5f},{lng + dlng:.5f}"


def suggest(cfg):
    lat, lng = cfg["center"]
    els = overpass(f'[out:json][timeout:60];nwr["amenity"="university"](around:4000,{lat},{lng});out tags bb;')
    unis = [e for e in els if e.get("bounds") and e.get("tags", {}).get("name")]
    if not unis:
        print("No OSM university outline near the center; read the campus map on the university's site and pass --streets.")
        return
    for e in sorted(unis, key=lambda e: -(e["bounds"]["maxlat"] - e["bounds"]["minlat"]) * (e["bounds"]["maxlon"] - e["bounds"]["minlon"])):
        b = e["bounds"]
        print(f'OSM {e["type"]} {e["id"]}: {e["tags"]["name"]}  bbox S {b["minlat"]:.5f} N {b["maxlat"]:.5f} '
              f'W {b["minlon"]:.5f} E {b["maxlon"]:.5f} ({m_between((b["minlat"], b["minlon"]), (b["maxlat"], b["minlon"])) / 1000:.1f}'
              f' x {m_between((b["minlat"], b["minlon"]), (b["minlat"], b["maxlon"])) / 1000:.1f} km)')
    b = max(unis, key=lambda e: (e["bounds"]["maxlat"] - e["bounds"]["minlat"]) * (e["bounds"]["maxlon"] - e["bounds"]["minlon"]))["bounds"]
    print("The largest outline is usually the whole landholding (farms, research parks); the main campus is the dense "
          "core of classroom buildings inside it. Compare with the university's own campus map.")
    pad = 0.004
    roads = overpass(f'[out:json][timeout:60];way["highway"~"^(primary|secondary|tertiary|trunk)$"]["name"]'
                     f'({b["minlat"] - pad},{b["minlon"] - pad},{b["maxlat"] + pad},{b["maxlon"] + pad});out tags center;')
    seen = {}
    for r in roads:
        c = r.get("center") or {}
        seen.setdefault(r["tags"]["name"], 0)
        seen[r["tags"]["name"]] += 1
    print("named major roads around it (OSM spelling, for --streets; most segments first):")
    for nm, n in sorted(seen.items(), key=lambda x: -x[1])[:30]:
        print(f"  {n:3d}  {nm}")


def build(cfg, streets, write):
    names = [s.split("|") for s in streets]
    rx = "|".join(n for group in names for n in group)
    els = overpass(f'[out:json][timeout:90];way["highway"]["name"~"^({rx})$"]({bbox(cfg, 5000)});out body;>;out skel qt;')
    nodes = {e["id"]: (e["lat"], e["lon"]) for e in els if e["type"] == "node"}
    by = []
    for group in names:
        ids = set()
        for e in els:
            if e["type"] == "way" and e["tags"].get("name") in group:
                ids.update(e["nodes"])
        if not ids:
            sys.exit(f"no OSM road named {group} within 5 km of the campus center")
        by.append(ids)
    corners, how = [], []
    for i in range(len(by)):
        a, b = by[i - 1], by[i]   # corner i = where street i-1 meets street i
        shared = [nodes[n] for n in a & b if n in nodes]
        if shared:
            c = (sum(p[0] for p in shared) / len(shared), sum(p[1] for p in shared) / len(shared))
            how.append("shared node")
        else:
            pa, pb = [nodes[n] for n in a if n in nodes], [nodes[n] for n in b if n in nodes]
            d, p, q = min((m_between(p, q), p, q) for p in pa for q in pb)
            if d > 250:
                sys.exit(f"{names[i - 1][0]} and {names[i][0]} come no closer than {d:.0f} m: not consecutive edges")
            c, how = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), how + [f"closest approach {d:.0f} m (grade-separated)"]
        corners.append([round(c[0], 6), round(c[1], 6)])
    # corner i joins street i-1 and street i, so edge i (corner i -> corner i+1) runs along street i
    print("corners:")
    for i, c in enumerate(corners):
        print(f"  {names[i - 1][0]} x {names[i][0]}: {c}  ({how[i]})")
    k = math.cos(math.radians(corners[0][0]))
    for i, group in enumerate(names):
        a, b = corners[i], corners[(i + 1) % len(corners)]
        ax, ay, bx, by_ = a[1] * k, a[0], b[1] * k, b[0]
        dev = 0
        for n in by[i]:
            if n not in nodes:
                continue
            py, px = nodes[n][0], nodes[n][1] * k
            dx, dy = bx - ax, by_ - ay
            t = ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)
            if 0 <= t <= 1:
                cx, cy = ax + t * dx, ay + t * dy
                dev = max(dev, m_between((py, px / k), (cy, cx / k)))
        print(f"  edge along {group[0]}: {m_between(a, b):.0f} m, road within {dev:.0f} m of the straight edge"
              + ("  <- bends: add a corner on it" if dev > 80 else ""))
    wt = {"kind": "polygon", "note": f"main campus edges: {', '.join(g[0] for g in names)}; corners are OpenStreetMap "
                                     f"intersection nodes (aggregator/campus_geofence.py, {time.strftime('%Y-%m-%d')})",
          "points": corners, "edge_names": [g[0].lower().replace(" ", "_") for g in names]}
    lat, lng = cfg["center"]
    from places_enrich import inside_polygon
    print("campuses/<slug>.json center inside:", inside_polygon(lat, lng, corners), "(the center is only the discovery anchor)")
    if write:
        f = ROOT / "campuses" / f"{cfg['slug']}.json"
        raw = f.read_text()
        d = json.loads(raw)
        if "walk_target" in d:
            sys.exit(f"{f.name} already has a walk_target; remove it first to replace it")
        body = raw.rstrip()[:-1].rstrip()
        f.write_text(body + ',\n "walk_target": ' + json.dumps(wt) + "\n}\n")
        print(f"-> walk_target written to campuses/{f.name}")
    else:
        print(json.dumps(wt))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("campus")
    ap.add_argument("--suggest", action="store_true")
    ap.add_argument("--streets", nargs="+", help="boundary streets in order around the main campus; name variants with |")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    cfg = campus(a.campus)
    if a.suggest:
        suggest(cfg)
    if a.streets:
        build(cfg, a.streets, a.write)


if __name__ == "__main__":
    main()
