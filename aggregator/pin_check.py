#!/usr/bin/env python3
"""Settle the pins select_roster flagged coord_review, with open sources, before a campus goes to Rate My Rent.

select_roster flags a pin when the NAD address point and the Google pin are > 60 m apart, or no footprint was found
(pin_unverified). Most flags on a new campus are one of three things (12 campuses, 245 flags, 2026-12-17):
  - a big complex: the address point is the entrance or leasing office, the buildings are a block deep (60-300 m apart);
  - a wrong street address in the data (the leasing office's, a sister building's, an old number): Flats II had
    250 Vine St (the Flats on Vine office) for 250 Brodbelt Ln; Hudson at East 12518 for 12530; The W 2500 for 2550;
  - a geocoder that matched the wrong place (Census put 7000 SW 91st St Gainesville in a 2200-block subdivision).

For every flagged building this gathers up to four points and votes:
  cur     the roster pin (NAD point / footprint)            public domain
  google  the Google Places pin (private/place_ids.json)   used only to vote, never stored
  census  US Census geocoder on the address                 public domain        (cache/census_geo.json)
  osm     an OpenStreetMap feature with the building's name (ODbL)              (cache/osm_named.json)
Rules, first match wins (decision.method):
  1. two_sources_agree   two of cur/google/census within 60 m       -> the public-domain point of the pair
  2. osm_named_building  OSM feature with the name, a source <= 60 m -> that source; none near -> the OSM point
  3. spread_complex      every source within 300 m of the others,   -> cur (it is on the property)
                         or cur and Google within 200 m (a lone far Census point is a Census miss: it interpolates)
  4. needs_web           anything else                               -> listed in pin_check.md; check the address
     with a web search (leasing office vs property address, sister buildings, new numbers), geocode the corrected
     address, look at the point on openstreetmap.org (Claude in Chrome), then add the result to coord_overrides.json
     by hand with "method": "web_verified", "address" if it changed, and "why" (what was wrong, the source URL).

  python3 aggregator/pin_check.py <slug>            report only: private/pin_check.json + pin_check.md
  python3 aggregator/pin_check.py <slug> --apply    also writes rules 1-3 to coord_overrides.json (select_roster
                                                    keeps them on every rebuild) and patches out/buildings.json now
Rerunning is cheap: census and OSM answers are cached. Hand entries in coord_overrides.json are never overwritten.
"""
import argparse, json, math, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "fml-rebuild-pin-check/1.0"}
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter",
            "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
AGREE_M, SPREAD_M, CUR_GOOGLE_M = 60, 300, 200
STOP = {"the", "apartments", "apartment", "apts", "at", "on", "of", "student", "living", "and", "townhomes", "townhouses",
        "condos", "condominium", "condominiums", "residences", "lofts", "flats", "homes"}
AUTO = {"two_sources_agree", "osm_named_building", "spread_complex"}


def dist(a, b):
    if not a or not b:
        return None
    la = math.radians((a[0] + b[0]) / 2)
    return round(math.hypot((a[0] - b[0]) * 111320, (a[1] - b[1]) * 111320 * math.cos(la)))


def words(s):
    return {w for w in re.sub(r"[^a-z0-9 ]", " ", (s or "").lower().replace("&", " and ")).split() if w not in STOP}


def census(addr, cache):
    if addr in cache:
        return cache[addr]
    q = urllib.parse.urlencode({"address": addr, "benchmark": "Public_AR_Current", "format": "json"})
    try:
        m = json.load(urllib.request.urlopen(
            "https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?" + q, timeout=30))["result"]["addressMatches"]
        cache[addr] = [round(m[0]["coordinates"]["y"], 6), round(m[0]["coordinates"]["x"], 6), m[0]["matchedAddress"]] if m else None
    except Exception:
        return None                      # not cached: retried next run
    time.sleep(0.3)
    return cache[addr]


def osm_features(box, cache_f):
    """Named buildings and residential areas in the box, fetched in 3x3 tiles (one big query times out)."""
    key = ",".join(f"{v:.3f}" for v in box)
    cache = json.loads(cache_f.read_text()) if cache_f.exists() else {}
    if key in cache:
        return cache[key]
    s, w, n, e = box
    feats = []
    for i in range(3):
        for j in range(3):
            a, b, c, d = s + (n - s) * i / 3, w + (e - w) * j / 3, s + (n - s) * (i + 1) / 3, w + (e - w) * (j + 1) / 3
            bb = f"{a},{b},{c},{d}"
            q = (f'[out:json][timeout:90];(way({bb})["name"]["building"];way({bb})["name"]["landuse"="residential"];'
                 f'way({bb})["name"]["residential"];relation({bb})["name"]["building"];'
                 f'relation({bb})["name"]["landuse"="residential"];node({bb})["name"]["building"];);out center tags;')
            for k in range(6):
                try:
                    req = urllib.request.Request(OVERPASS[k % len(OVERPASS)], data=urllib.parse.urlencode({"data": q}).encode(), headers=UA)
                    els = json.load(urllib.request.urlopen(req, timeout=120))["elements"]
                    break
                except Exception:
                    time.sleep(8 * (k + 1))
            else:
                print(f"  OSM tile {i},{j} failed on every server: rerun later", file=sys.stderr)
                return None
            feats += [[e2["tags"]["name"], [e2["center"]["lat"], e2["center"]["lon"]] if "center" in e2 else [e2["lat"], e2["lon"]]]
                      for e2 in els if "center" in e2 or "lat" in e2]
            time.sleep(2)
    cache[key] = feats
    cache_f.write_text(json.dumps(cache))
    return feats


def decide(r):
    pts = {k: r[k] for k in ("cur", "google", "census") if r.get(k)}
    pairs = sorted((dist(pts[a], pts[b]), a, b) for i, a in enumerate(pts) for b in list(pts)[i + 1:])
    for d, a, b in pairs:
        if d <= AGREE_M:
            keep = a if a != "google" else b
            return {"method": "two_sources_agree", "pt": pts[keep], "from": keep, "why": f"{a}+{b} {d} m apart"}
    if r.get("osm"):
        near = sorted((dist(p, r["osm"]["pt"]), k) for k, p in pts.items())
        if near and near[0][0] <= AGREE_M and near[0][1] != "google":
            return {"method": "osm_named_building", "pt": pts[near[0][1]], "from": near[0][1],
                    "why": f"OSM '{r['osm']['name']}' {near[0][0]} m from {near[0][1]}"}
        if not near or near[0][0] <= SPREAD_M:
            return {"method": "osm_named_building", "pt": r["osm"]["pt"], "from": "osm",
                    "why": f"OSM '{r['osm']['name']}' (ODbL); nearest source {near[0][0] if near else '-'} m"}
    if len(pts) >= 2 and "cur" in pts and all(d <= SPREAD_M for d, _, _ in pairs):
        return {"method": "spread_complex", "pt": pts["cur"], "from": "cur",
                "why": f"sources {pairs[0][0]}-{pairs[-1][0]} m apart: one big property"}
    if "cur" in pts and "google" in pts and dist(pts["cur"], pts["google"]) <= CUR_GOOGLE_M:
        return {"method": "spread_complex", "pt": pts["cur"], "from": "cur",
                "why": f"roster and Google {dist(pts['cur'], pts['google'])} m apart; Census off (street interpolation)"}
    return {"method": "needs_web", "pt": None, "from": None,
            "why": "only one source" if len(pts) < 2 else f"sources up to {pairs[-1][0]} m apart"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--reuse", action="store_true", help="decide again from private/pin_check.json, no network")
    a = ap.parse_args()
    d = ROOT / "data" / a.slug
    (d / "cache").mkdir(exist_ok=True)
    (d / "private").mkdir(exist_ok=True)
    bl = json.loads((d / "out" / "buildings.json").read_text())
    flagged = [b for b in bl if b.get("coord_review")]
    pid_f, cp_f = d / "private" / "place_ids.json", d / "cand_places.json"
    pids = json.loads(pid_f.read_text()) if pid_f.exists() else {}
    gpin = {x["place_id"]: [x["lat"], x["lng"]] for x in (json.loads(cp_f.read_text()) if cp_f.exists() else []) if x.get("place_id")}
    prev = d / "private" / "pin_check.json"
    if a.reuse and prev.exists():
        flagged = []                     # rows come from the last run below
    cc_f = d / "cache" / "census_geo.json"
    ccache = json.loads(cc_f.read_text()) if cc_f.exists() else {}
    rows = []
    for b in flagged:
        cz = census(b["address"], ccache) if b.get("address") else None
        rows.append({"objectID": b["objectID"], "name": b["canonical_name"], "address": b.get("address"),
                     "coord_method": b.get("coord_method"), "held": bool(b.get("publish_hold")),
                     "cur": [b["lat"], b["lng"]] if b.get("lat") is not None else None,
                     "google": gpin.get(pids.get(b["objectID"])), "census": cz[:2] if cz else None})
    cc_f.write_text(json.dumps(ccache, indent=0))
    if a.reuse and prev.exists():
        rows = [{k: v for k, v in r.items() if k != "decision"} for r in json.loads(prev.read_text())]
    allp = [] if a.reuse else [p for r in rows for p in (r["cur"], r["google"], r["census"]) if p]
    if allp:
        box = (min(p[0] for p in allp) - .008, min(p[1] for p in allp) - .008, max(p[0] for p in allp) + .008, max(p[1] for p in allp) + .008)
        feats = osm_features(box, d / "cache" / "osm_named.json") or []
        for r in rows:
            pts = [p for p in (r["cur"], r["google"], r["census"]) if p]
            want = words(r["name"])
            if not pts or not want:
                continue
            mid = [sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)]
            best = None
            for nm, pt in feats:
                w = words(nm)
                if not w or dist(mid, pt) > 800:
                    continue
                sc = len(want & w) / len(want | w)
                if sc >= 0.5 and (not best or sc > best[0] or (sc == best[0] and dist(mid, pt) < dist(mid, best[2]))):
                    best = (sc, nm, pt)
            if best:
                r["osm"] = {"name": best[1], "pt": best[2], "score": round(best[0], 2)}
    ov_f = d / "coord_overrides.json"
    ov = json.loads(ov_f.read_text()) if ov_f.exists() else {}
    for r in rows:
        hand = ov.get(r["name"], {})
        r["decision"] = ({"method": "web_verified", "pt": [hand["lat"], hand["lng"]], "from": "hand", "why": hand.get("why", "")[:120]}
                         if hand.get("method") == "web_verified" else decide(r))
    (d / "private" / "pin_check.json").write_text(json.dumps(rows, indent=1))     # has Google pins: private only
    from collections import Counter
    cnt = Counter(r["decision"]["method"] for r in rows)
    md = [f"# Pin check: {a.slug}", "", f"{len(rows)} pins flagged coord_review: " + ", ".join(f"{k} {v}" for k, v in sorted(cnt.items())), "",
          "Rules and the hand step for needs_web: `aggregator/pin_check.py` docstring, PLAYBOOK Part 1 coordinates.", ""]
    web = [r for r in rows if r["decision"]["method"] == "needs_web"]
    if web:
        md += ["## needs_web (check the address, then coord_overrides.json by hand)", ""]
        md += [f"- {r['name']} ({r['address']}){' [held]' if r['held'] else ''}: {r['decision']['why']}" for r in web]
        md.append("")
    md += ["## Settled", ""] + [f"- {r['name']}: {r['decision']['method']} ({r['decision']['why']})" for r in rows if r["decision"]["method"] != "needs_web"]
    (d / "pin_check.md").write_text("\n".join(md) + "\n")
    print(f"{a.slug}: {len(rows)} flagged, {dict(cnt)}")
    if not a.apply:
        return
    by_id = {b["objectID"]: b for b in bl}
    n = 0
    for r in rows:
        dcs = r["decision"]
        if dcs["method"] not in AUTO or r["name"] in ov:        # a hand entry always wins
            continue
        ov[r["name"]] = {"lat": round(dcs["pt"][0], 6), "lng": round(dcs["pt"][1], 6), "method": dcs["method"], "why": dcs["why"]}
        b = by_id[r["objectID"]]
        b["lat"], b["lng"], b["coord_method"], b["coord_review"] = ov[r["name"]]["lat"], ov[r["name"]]["lng"], dcs["method"], False
        n += 1
    for name, o in ov.items():                                  # hand entries (web_verified) reach buildings.json too
        b = next((x for x in bl if x["canonical_name"] == name), None)
        if b and o.get("method") == "web_verified" and (b.get("coord_review") or (b["lat"], b["lng"]) != (o["lat"], o["lng"])):
            b["lat"], b["lng"], b["coord_method"], b["coord_review"] = o["lat"], o["lng"], "web_verified", False
            if o.get("address"):
                b["address"] = o["address"]
            n += 1
    ov_f.write_text(json.dumps(ov, indent=1))
    (d / "out" / "buildings.json").write_text(json.dumps(bl, indent=1))
    print(f"  applied {n} pins to coord_overrides.json and out/buildings.json")


if __name__ == "__main__":
    main()
