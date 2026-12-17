"""Walk time to campus and Google rating for every building on a campus, with Rebuild's own Google key.

Replaces FML_Data's rentright_buildings/places/walk_to_campus.py (Routes API, WALK, to the nearest point on the
campus perimeter) and the rating part of fetch_places.py (Places API New). Photos are NOT fetched: building photos come
from each property's own site (building_photos.py).

  python3 places_enrich.py ut_austin --buildings <live dir or json> [--fresh-ratings] [--limit N] [--no-google]

Inputs: one record per building with objectID, canonical_name, address, _geoloc and, when known, place_id
(tools/rmr-discrepancy-updater/live/*.json from --refresh-live, or a JSON list of such records).
Walk target: campuses/<slug>.json "walk_target": {"kind": "box", "corners": {"sw","nw","ne","se": [lat,lng]}}, or
{"kind": "polygon", "points": [[lat,lng], ...], "edge_names": [...]} for a campus not aligned to north (A&M)
(a building inside the box is 0 min, no call); without it, the campus "center" point.

Rating: Place Details by the known place_id; otherwise Text Search "<name>, <address>" biased to the building's pin,
accepted only when the result is within 150 m of the pin and the name or street number agrees.

Output: data/<slug>/private/places_enrich.json (gitignored: Google content and place ids stay out of the public repo).
Key: GOOGLE_PLACES_API_KEY (.env), else GOOGLE_MAPS_KEY, else ~/.google_maps_key. Every billed call is logged to
data/<slug>/places_call_log.csv with an estimated cost.
"""
import argparse, csv, glob, json, math, os, re, sys, time, urllib.error, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import campus, load_env, haversine_m, name_sim, street_number  # noqa: E402

ROUTES_URL = "https://routes.googleapis.com/directions/v2:computeRoutes"
PLACES = "https://places.googleapis.com/v1"
COST = {"routes_walk": 0.005, "details_rating": 0.02, "searchText_rating": 0.035}
M_PER_MI = 1609.344


def api_key():
    load_env()
    k = os.environ.get("GOOGLE_PLACES_API_KEY") or os.environ.get("GOOGLE_MAPS_KEY")
    if not k and (Path.home() / ".google_maps_key").exists():
        k = (Path.home() / ".google_maps_key").read_text()
    if not (k or "").strip():
        sys.exit("no Google key: GOOGLE_PLACES_API_KEY in .env, GOOGLE_MAPS_KEY, or ~/.google_maps_key")
    return k.strip()


def call(cfg, url, key, fieldmask, body=None, what=""):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                 method="POST" if body is not None else "GET",
                                 headers={"Content-Type": "application/json", "X-Goog-Api-Key": key,
                                          "X-Goog-FieldMask": fieldmask})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                out = json.loads(r.read())
            break
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 503) and attempt < 2:
                time.sleep(1.5 * (attempt + 1))
                continue
            raise RuntimeError(f"{what} HTTP {e.code}: {e.read().decode()[:300]}")
    log = cfg["dir"] / "places_call_log.csv"
    new = not log.exists()
    with open(log, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["ts", "endpoint", "est_usd", "n_results", "note"])
        w.writerow([time.strftime("%Y-%m-%dT%H:%M:%S"), what, COST.get(what, 0.035), 1, "places_enrich"])
    time.sleep(0.1)
    return out


# ---- walk target -----------------------------------------------------------------------------------------------
def edges(c):
    return [("south", c["sw"], c["se"]), ("east", c["se"], c["ne"]), ("north", c["ne"], c["nw"]), ("west", c["nw"], c["sw"])]


def nearest_on_segment(lat, lng, a, b):
    kx = math.cos(math.radians((a[0] + b[0]) / 2))
    px, py, ax, ay, bx, by = lng * kx, lat, a[1] * kx, a[0], b[1] * kx, b[0]
    dx, dy = bx - ax, by - ay
    s2 = dx * dx + dy * dy
    t = 0.0 if s2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / s2))
    return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))


def inside_polygon(lat, lng, pts):
    """Ray casting; pts = [[lat, lng], ...] in order (closed implicitly)."""
    inside, j = False, len(pts) - 1
    for i in range(len(pts)):
        (yi, xi), (yj, xj) = pts[i], pts[j]
        if (yi > lat) != (yj > lat) and lng < (xj - xi) * (lat - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def target(cfg, lat, lng):
    """(edge, (lat,lng)) to route to, or ("inside", None)."""
    wt = cfg.get("walk_target") or {}
    if wt.get("kind") == "polygon":
        # a campus whose edges are not north/south/east/west streets (A&M: a rotated quadrilateral of University Dr,
        # Texas Ave, George Bush Dr and Wellborn Rd). points: [[lat, lng], ...]; edge_names[i] names points[i]->points[i+1]
        pts, names = wt["points"], wt.get("edge_names") or []
        if inside_polygon(lat, lng, pts):
            return "inside", None
        cands = [(names[i] if i < len(names) else f"edge{i}", nearest_on_segment(lat, lng, pts[i], pts[(i + 1) % len(pts)]))
                 for i in range(len(pts))]
        return min(cands, key=lambda x: haversine_m(lat, lng, x[1][0], x[1][1]))
    if wt.get("kind") == "box":
        c = wt["corners"]
        lats, lngs = [p[0] for p in c.values()], [p[1] for p in c.values()]
        if min(lats) <= lat <= max(lats) and min(lngs) <= lng <= max(lngs):
            return "inside", None
        best = min(((n, nearest_on_segment(lat, lng, a, b)) for n, a, b in edges(c)),
                   key=lambda x: haversine_m(lat, lng, x[1][0], x[1][1]))
        return best
    return "center", tuple(cfg["center"])


def walk(cfg, key, lat, lng, dest, polyline=False):
    body = {"origin": {"location": {"latLng": {"latitude": lat, "longitude": lng}}},
            "destination": {"location": {"latLng": {"latitude": dest[0], "longitude": dest[1]}}},
            "travelMode": "WALK", "units": "IMPERIAL"}
    mask = "routes.distanceMeters,routes.duration" + (",routes.polyline.encodedPolyline" if polyline else "")
    d = call(cfg, ROUTES_URL, key, mask, body, "routes_walk")
    r = (d.get("routes") or [{}])[0]
    if r.get("distanceMeters") is None and r.get("duration") == "0s":
        # origin and destination are the same spot to Google (a building on the campus edge: A&M's The Jay)
        r = dict(r, distanceMeters=haversine_m(lat, lng, dest[0], dest[1]))
    if r.get("distanceMeters") is None or not str(r.get("duration", "")).endswith("s"):
        raise RuntimeError(f"no walking route: {d}")
    out = (round(r["distanceMeters"] / M_PER_MI, 2), round(float(r["duration"][:-1]) / 60))
    return out + ((r.get("polyline") or {}).get("encodedPolyline"),) if polyline else out


def site_route(cfg, key, lat, lng):
    """The site's own walk definition (rate-my-rent products/ut-leases.tsx Wgm / Wg): a route to the nearest point on
    campus "site_walk_segment" (UT: Guadalupe St, the Drag), with its polyline for the map.
    Returns [polyline, miles, minutes, dest_lat, dest_lng]."""
    if cfg.get("site_walk_segment"):
        a, b = cfg["site_walk_segment"]
        dest = nearest_on_segment(lat, lng, a, b)
    else:
        # campuses with no single street the site measures to (A&M): the nearest point of the walk_target geofence
        edge, dest = target(cfg, lat, lng)
        if edge == "inside":
            return ["", 0.0, 0, round(lat, 6), round(lng, 6)]
    mi, mins, poly = walk(cfg, key, lat, lng, dest, polyline=True)
    return [poly, mi, mins, round(dest[0], 6), round(dest[1], 6)]


# ---- rating ----------------------------------------------------------------------------------------------------
RATING_MASK = "id,displayName,formattedAddress,location,rating,userRatingCount"


def rating(cfg, key, b):
    pid = b.get("place_id")
    if pid:
        p = call(cfg, f"{PLACES}/places/{pid}", key, RATING_MASK, None, "details_rating")
        return p, "place_id"
    lat, lng = b["_geoloc"]["lat"], b["_geoloc"]["lng"]
    q = f"{b['canonical_name']}, {b.get('address') or cfg['city']}"
    body = {"textQuery": q, "maxResultCount": 3,
            "locationBias": {"circle": {"center": {"latitude": lat, "longitude": lng}, "radius": 500.0}}}
    d = call(cfg, f"{PLACES}/places:searchText", key, ",".join("places." + f for f in RATING_MASK.split(",")), body,
             "searchText_rating")
    for p in d.get("places") or []:
        loc = p.get("location") or {}
        dist = haversine_m(lat, lng, loc.get("latitude", 0), loc.get("longitude", 0))
        nm = name_sim(b["canonical_name"], (p.get("displayName") or {}).get("text") or "")
        same_no = street_number(b.get("address") or "") and \
            street_number(b.get("address") or "") == street_number(p.get("formattedAddress") or "")
        if dist <= 150 and (nm >= 55 or same_no):
            return p, f"search (d={dist:.0f} m, name={nm:.2f})"
    # Large complexes: Google's pin can sit on the leasing office 150-400 m from ours (A&M 12-13: The Penny, Verve,
    # The Cottages). Farther out only the same name counts.
    for p in d.get("places") or []:
        loc = p.get("location") or {}
        dist = haversine_m(lat, lng, loc.get("latitude", 0), loc.get("longitude", 0))
        nm = name_sim(b["canonical_name"], (p.get("displayName") or {}).get("text") or "")
        if dist <= 400 and nm >= 90:
            return p, f"search wide (d={dist:.0f} m, name={nm:.2f})"
    return None, "no match within 150 m (or same name within 400 m)"


def load_buildings(src):
    files = sorted(glob.glob(str(Path(src) / "*.json"))) if Path(src).is_dir() else [src]
    out = []
    for f in files:
        if Path(f).name.startswith("_"):
            continue
        d = json.loads(Path(f).read_text())
        for x in (d if isinstance(d, list) else [d]):
            b = x.get("building", x)
            if not b.get("_geoloc") and b.get("lat") is not None and b.get("lng") is not None:
                # a campus's own out/buildings.json (lat, lng, google_place_id) rather than a live catalog record
                pf = Path(f).resolve().parent.parent / "private" / "place_ids.json"   # place ids live outside tracked files
                pids = json.loads(pf.read_text()) if pf.exists() else {}
                b = dict(b, _geoloc={"lat": b["lat"], "lng": b["lng"]},
                         place_id=b.get("place_id") or b.get("google_place_id") or pids.get(b.get("objectID")))
            if b.get("entity_type") == "condo_community" or str(b.get("publish_hold") or "").startswith("condo community"):
                continue          # held county condo rows stay out of every Google step (Elijah 2026-12-16)
            if b.get("objectID") and b.get("_geoloc"):
                out.append(b)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("campus")
    ap.add_argument("--buildings", required=True)
    ap.add_argument("--only", help="comma-separated objectIDs")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--fresh-ratings", action="store_true", help="re-read ratings already in the output file")
    ap.add_argument("--no-google", action="store_true", help="geometry only (straight-line distance), no calls")
    ap.add_argument("--site-tables", action="store_true",
                    help="also route to the site's walk segment and write private/site_walk_tables.json (Wg, Wgm entries)")
    a = ap.parse_args()
    cfg = campus(a.campus)
    key = None if a.no_google else api_key()
    bl = load_buildings(a.buildings)
    if a.only:
        keep = set(a.only.split(","))
        bl = [b for b in bl if b["objectID"] in keep]
    bl = bl[:a.limit] if a.limit else bl
    outf = cfg["dir"] / "private" / "places_enrich.json"
    outf.parent.mkdir(exist_ok=True)
    out = json.loads(outf.read_text()) if outf.exists() else {}
    fails = []
    for i, b in enumerate(bl, 1):
        oid = b["objectID"]
        # walk from "walk_from" when the record's pin is known wrong (A&M 12-13: Ever College Station's site pin is
        # rounded to 3 decimals, 430 m off); the tables stay keyed by the record's own pin, which the site looks up
        lat, lng = (b["walk_from"]["lat"], b["walk_from"]["lng"]) if b.get("walk_from") else (b["_geoloc"]["lat"], b["_geoloc"]["lng"])
        rec = out.get(oid) or {}
        rec.update(name=b["canonical_name"], lat=lat, lng=lng)
        edge, dest = target(cfg, lat, lng)
        same_pin = rec.get("walk_from") == [lat, lng]
        if edge == "inside":
            rec.update(walk_min=0, walk_mi=0.0, walk_edge="inside", walk_source="inside_box", walk_from=[lat, lng])
        elif not (same_pin and rec.get("walk_source") == "routes_api"):
            straight = round(haversine_m(lat, lng, dest[0], dest[1]) / M_PER_MI, 2)
            if a.no_google:
                rec.update(walk_mi=straight, walk_min=None, walk_edge=edge, walk_source="straight_line")
            else:
                try:
                    mi, mins = walk(cfg, key, lat, lng, dest)
                    rec.update(walk_mi=mi, walk_min=mins, walk_edge=edge, walk_source="routes_api", walk_from=[lat, lng])
                except Exception as e:  # noqa: BLE001
                    fails.append((oid, "walk", str(e)[:150]))
        if not a.no_google and (a.fresh_ratings or "rating_checked" not in rec):
            try:
                p, how = rating(cfg, key, b)
                rec.update(rating_checked=time.strftime("%Y-%m-%d"), rating_match=how,
                           place_id=(p or {}).get("id"), google_name=((p or {}).get("displayName") or {}).get("text"),
                           google_rating=(p or {}).get("rating"), google_rating_count=(p or {}).get("userRatingCount"))
            except Exception as e:  # noqa: BLE001
                fails.append((oid, "rating", str(e)[:150]))
        if a.site_tables and not a.no_google and not (same_pin and rec.get("site_route")):
            try:
                rec["site_route"] = site_route(cfg, key, lat, lng)
            except Exception as e:  # noqa: BLE001
                fails.append((oid, "site_route", str(e)[:150]))
        out[oid] = rec
        print(f"[{i}/{len(bl)}] {b['canonical_name'][:34]:34} walk {rec.get('walk_min')} min / {rec.get('walk_mi')} mi"
              f" ({rec.get('walk_edge')})  rating {rec.get('google_rating')} ({rec.get('google_rating_count')})"
              f"  {rec.get('rating_match', '')}", flush=True)
        if i % 20 == 0:
            outf.write_text(json.dumps(out, indent=1, ensure_ascii=False))
    outf.write_text(json.dumps(out, indent=1, ensure_ascii=False))
    if a.site_tables:
        tab = {"Wg": {}, "Wgm": {}}
        for b in bl:
            r = out[b["objectID"]].get("site_route")
            if r:
                g = b["_geoloc"]
                tab["Wg"][f"{g['lat']:.4f},{g['lng']:.4f}"] = r[1]
                if r[0]:   # no route for a building inside the geofence: its distance is 0
                    tab["Wgm"][b["canonical_name"]] = r
        tf = outf.parent / "site_walk_tables.json"
        tf.write_text(json.dumps(tab, indent=1))
        print(f"-> {tf.name}: {len(tab['Wgm'])} routes")
    print(f"-> {outf.relative_to(cfg['dir'].parent.parent)}  ({len(out)} buildings)")
    for f in fails:
        print("FAILED", *f)


if __name__ == "__main__":
    main()
