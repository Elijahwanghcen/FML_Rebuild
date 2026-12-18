"""What the new-campus profiles are missing, and whether the gap is in the source data or was dropped by the publisher.

Reads data/<campus>/publish/new_profiles.json (what tools/rmr-building-publisher/new_profiles.py built) and the source
files it was built from (out/buildings.json, out/amenities.json, out/photos.json, photos_wide.json, newest
out/units_<date>.json). Written 2026-12-17 after the first live load: every gap then was a source gap except 7 layout
images the publisher drops on purpose (one image shown for different bed counts).

  python3 profile_gaps.py [campus ...]        # default: every campus with publish/new_profiles.json
  python3 profile_gaps.py --json out.json     # also write the per-building list
"""
import argparse, glob, json, sys
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


def gaps(c):
    d = DATA / c
    B = {b["objectID"]: b for b in json.loads((d / "out/buildings.json").read_text())}
    NP = json.loads((d / "publish/new_profiles.json").read_text())["buildings"]
    am = {a["objectID"]: a for a in json.loads((d / "out/amenities.json").read_text())}
    U = defaultdict(list)
    for r in json.loads(Path(sorted(glob.glob(str(d / "out/units_20*.json")))[-1]).read_text()):
        U[r["property_objectID"]].append(r)
    rows = []
    for x in NP:
        o, ch, b, src = x["objectID"], x["changes"], B[x["objectID"]], U.get(x["objectID"], [])
        g = []
        fp = ch.get("floorPlans") or {}
        if not fp:
            g.append(("no_floor_plans", "placeholder rows only" if src else "no rows in scrape"))
        elif not any(p.get("layout_image_url") for p in fp.values()):
            g.append(("no_plan_images", "dropped by publisher (shared image)" if any(r.get("layout_image_url") for r in src) else "none in scrape"))
        if fp and not any(p.get("base_rent") for p in fp.values()):
            g.append(("no_rent", "dropped by publisher" if any(r.get("price_min") for r in src) else "none in scrape"))
        if "website" not in ch:
            g.append(("no_website", f"none in data (site_status {b.get('site_status')})" if not b.get("website_url") else "url dropped (not https?)"))
        if "amenities" not in ch:
            a = am.get(o)
            g.append(("no_amenities", "no entry" if not a else "empty entry"))
        n = len(ch.get("gallery") or [])
        if n < 5:
            g.append(("photos_under_5", f"{n} photos"))
        if "image" not in ch:
            g.append(("no_cover", "no photos"))
        if "address" not in ch:
            g.append(("no_address", "blank in buildings.json"))
        if not b.get("management_company"):
            g.append(("no_management", "management_company empty"))
        rows += [{"campus": c, "objectID": o, "name": b["canonical_name"], "gap": k, "why": w} for k, w in g]
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("campuses", nargs="*")
    ap.add_argument("--json")
    a = ap.parse_args()
    cs = a.campuses or sorted(p.parent.parent.name for p in DATA.glob("*/publish/new_profiles.json"))
    allrows = [r for c in cs for r in gaps(c)]
    by = Counter((r["gap"], r["why"]) for r in allrows)
    per = Counter((r["gap"], r["campus"]) for r in allrows)
    for k in sorted({g for g, _ in by}):
        top = ", ".join(f"{c} {n}" for (g, c), n in per.most_common() if g == k)[:120]
        print(f"{k:16} {sum(n for (g, _), n in by.items() if g == k):5}   {top}")
        for (g, w), n in sorted(by.items()):
            if g == k:
                print(f"{'':16} {n:5}   - {w}")
    if a.json:
        Path(a.json).write_text(json.dumps(allrows, indent=1))


if __name__ == "__main__":
    main()
