#!/usr/bin/env python3
"""Standalone Hilltop re-scrape for debugging suspicious base_rent values.

Reuses the production extractor (extractors.http_extractors.wp_entrata_json)
and record shape from run.py, plus a _debug block pairing any implausibly
cheap extracted unit (base_rent < $100) with the raw feed rate entry that
produced it. Writes test/hilltop_test_<date>.json (overwrites same-day file).
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent
sys.path.insert(0, str(PARENT))

from extractors.http_extractors import wp_entrata_json, fetch  # noqa: E402
from run import slugify  # noqa: E402

RENT_FLOOR = 100  # anything below this is flagged as suspicious


def main():
    cfg = json.load(open(PARENT / "properties_config.json", encoding="utf-8"))
    prop = next(p for p in cfg["properties"] if p["property_name"] == "Hilltop")

    rows = wp_entrata_json(prop["url"], prop["params"])

    now = datetime.now(timezone.utc)
    record = {
        "objectID": slugify(prop["property_name"]),
        "property_name": prop["property_name"],
        "address": prop.get("address", ""),
        "source_url": prop["url"],
        "source_type": prop.get("source_type", "first_party"),
        "scraped_at": now.isoformat(timespec="seconds"),
        "scraped_ts": int(now.timestamp()),
        "units": rows,
    }

    # Pull the raw feed again and attach the rate entries behind any
    # suspiciously cheap extracted unit, so the evidence sits in one file.
    feed = json.loads(fetch(prop["params"]["api_url"]))
    cats = feed.get("categories") if isinstance(feed, dict) and "categories" in feed else feed
    raw_rates = {}  # plan name -> rates list
    for cat, cdata in (cats or {}).items():
        for fp in cdata.get("floorplans", []):
            raw_rates[fp.get("name", "")] = fp.get("rates") or []

    suspicious = []
    for r in rows:
        rent = r.get("base_rent")
        if isinstance(rent, (int, float)) and 0 < rent < RENT_FLOOR:
            plan = r["unit_or_floorplan_label"].split(" (")[0]
            suspicious.append({
                "unit_or_floorplan_label": r["unit_or_floorplan_label"],
                "extracted_base_rent": rent,
                "raw_feed_rates": raw_rates.get(plan, []),
            })

    record["_debug"] = {
        "suspicious_rent_floor": RENT_FLOOR,
        "suspicious_units": suspicious,
        "finding": (
            "wp_entrata_json (extractors/http_extractors.py:172) uses any truthy "
            "special_value as the effective rent: "
            "`effective = _num(special) if special else r.get('value')`. "
            "The Hilltop feed carries a junk special_value on one rate, which "
            "replaces the real 'value' rent for that unit."
        ),
    }

    out = HERE / f"hilltop_test_{now.date().isoformat()}.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(record, f, indent=2, ensure_ascii=False)

    print(f"wrote {out} ({len(rows)} units, {len(suspicious)} suspicious)")
    for r in rows:
        print(f"  {r['unit_or_floorplan_label']:28} base_rent={r['base_rent']!r:8} "
              f"status={r['price_status']}")
    for s in suspicious:
        print(f"\nSUSPICIOUS: {s['unit_or_floorplan_label']} -> {s['extracted_base_rent']}")
        for rr in s["raw_feed_rates"]:
            print(f"  raw rate: {json.dumps(rr)}")


if __name__ == "__main__":
    main()
