"""Flat units for the UT buildings Rebuild found itself (unlocked configs with an "rmr_listing_id"), in the shape
tools/rmr-discrepancy-updater reads.

emit_flat_units.py only carries the locked buildings (FML_Data's 20-column sheet). The 26 buildings added to the UT
catalog on 2026-12-03 have Rebuild-only sources (appfolio_smart, sightmap, uptown_realty, ...), so their rows come from
the refresh's units file instead, rolled up to one row per plan the same way the building publisher does
(tools/rmr-building-publisher scraped_plans: rate tiers become a price range, vacancy lists group by beds/baths).
Sold-out plans with no price are left out when the building has 3+ priced plans (Elle West Ave lists 70 sold-out units).

  python3 emit_unlocked_flat_units.py ut_austin [--units data/ut_austin/out/units_DATE.json]
  -> data/ut_austin/out/flat_units_new_DATE.json   (feed it to discrepancy_updater.py --scrape, alone or merged)
"""
import argparse, json, re, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "aggregator"))
sys.path.insert(0, str(ROOT / "tools" / "rmr-discrepancy-updater"))
sys.path.insert(0, str(ROOT / "tools" / "rmr-building-publisher"))
from emit_flat_units import slugify, occupancy  # noqa: E402
import publish_buildings as PB  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("campus")
    ap.add_argument("--units")
    a = ap.parse_args()
    d = ROOT / "data" / a.campus
    conf = [p for p in json.loads((d / "listing_config.json").read_text())["properties"]
            if p.get("rmr_listing_id") and not p.get("locked") and not p.get("duplicate_of")]
    names = {}
    import csv
    for row in csv.DictReader(open(d / "publish" / "properties.csv")):
        names[slugify(row["canonical_name"])] = row["canonical_name"]
    units_f = Path(a.units) if a.units else sorted((d / "out").glob("units_20*.json"))[-1]
    day = re.search(r"(\d{4}-\d{2}-\d{2})", units_f.name).group(1)
    units = json.loads(units_f.read_text())
    out = []
    for p in conf:
        lid = p["rmr_listing_id"]
        if lid not in names:
            sys.exit(f"{lid} is not in {d / 'publish' / 'properties.csv'}: add its canonical name first")
        rows = [u for u in units if u["property_objectID"] == p["objectID"] and u.get("name") != "(extraction failed)"]
        plans = PB.scraped_plans(rows)
        priced = sum(1 for x in plans.values() if x.get("base_rent"))
        # RentCafe floor plan prices with no open unit (Avana: "none available — from 0001-01-01" on every row)
        none_open = bool(rows) and all(str(u.get("availability") or "").lower().startswith("none available") for u in rows)
        # one image on plans with different bed counts is a placeholder, not a layout (Avana: a 1-bed render on all 4)
        beds_by_img = {}
        for x in plans.values():
            if x.get("layout_image_url"):
                beds_by_img.setdefault(x["layout_image_url"], set()).add(x.get("beds"))
        for x in plans.values():
            if len(beds_by_img.get(x.get("layout_image_url"), ())) > 1:
                x["layout_image_url"] = None
        seen = set()
        for x in plans.values():
            if priced >= 3 and not x.get("base_rent") and "sold out" in str(x.get("availability")).lower():
                continue
            if re.fullmatch(r"(?i)floor ?plan \d+", x["unit_label"]) and x.get("beds") is not None:
                # internal RentCafe ids as names (Avana): name the plan by its beds/baths, like the other buildings
                x["unit_label"] = ("Studio" if not x["beds"] else f"{x['beds']:g} Bed") + f" / {x.get('baths') or 1:g} Bath"
            if none_open:
                x["availability"] = "No units open now"
            base = slugify(x["unit_label"].replace(PB.PER_PERSON, ""))
            oid = f"{lid}__{base}" + (f"-{int(x['sqft'])}" if x.get("sqft") else "")
            k = 2
            while oid in seen:
                oid, k = f"{lid}__{base}-{k}", k + 1
            seen.add(oid)
            out.append({"objectID": oid, "property_objectID": lid, "canonical_name": names[lid], "address": re.sub(r"\s*[\r\n]+\s*", ", ", p.get("address") or "") or None,
                        "unit_label": x["unit_label"], "beds": x.get("beds"), "baths": x.get("baths"), "sqft": x.get("sqft"),
                        "occupancy": occupancy(x["unit_label"]), "base_rent": x.get("base_rent"),
                        "price_status": "advertised" if x.get("base_rent") else "not_publicly_listed",
                        "availability": x.get("availability") or ("Available" if x.get("base_rent") else None),
                        "layout_image_url": x.get("layout_image_url"), "source_type": x.get("source_type") or "first_party_site",
                        "source_url": x.get("source_url"), "scraped_ts": rows[0].get("scraped_at") if rows else None})
    f = d / "out" / f"flat_units_new_{day}.json"
    f.write_text(json.dumps(out, indent=1))
    print(f"{len(out)} plans for {len(Counter(x['property_objectID'] for x in out))} buildings -> {f.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
