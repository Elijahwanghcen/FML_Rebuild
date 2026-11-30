#!/usr/bin/env python3
"""
Extract concession offers from the weekly scrape into a sidecar file, so the raw
marketing text stops riding along on every unit record in the Algolia index.

Reads the newest ../scraper/output/advertised_prices_*.json, writes
concessions_raw_<date>.json next to this script, dated from the source filename.

One object per distinct (property, concessions_raw) pair: units at one property
advertising identical text collapse into a single object listing every label;
differing text at the same property stays separate. concessions_type and
concessions_value are carried through exactly as run.py derived them, so the raw
text and the regex's guess sit side by side for evaluation.
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT_DIR = HERE.parent / "scraper" / "output"


def newest_scrape() -> Path:
    hits = sorted(OUT_DIR.glob("advertised_prices_*.json"))
    if not hits:
        sys.exit(f"no advertised_prices_*.json found in {OUT_DIR} -- run run.py first")
    return hits[-1]


def main():
    scrape = newest_scrape()
    date = re.search(r"(\d{4}-\d{2}-\d{2})", scrape.name).group(1)
    out_path = HERE / f"concessions_raw_{date}.json"

    props = json.loads(scrape.read_text())
    records, source_props = [], set()
    for p in props:
        # same key the units index builds: canonical name slugified, so the
        # sidecar joins to rentright_buildings.objectID like everything else
        cname = re.sub(r"\s*\([^)]*\)\s*$", "", p["property_name"]).strip()
        slug = re.sub(r"[^a-z0-9]+", "-", cname.lower()).strip("-")
        by_text = {}
        for u in p.get("units") or []:
            raw = u.get("concessions_raw")
            if not raw or not raw.strip():
                continue
            source_props.add(slug)
            entry = by_text.get(raw)
            if entry is None:
                entry = by_text[raw] = {
                    "property_objectID": slug,
                    "canonical_name": cname,
                    "source_url": p.get("source_url"),
                    "scraped_ts": p.get("scraped_ts"),
                    "concessions_raw": raw,
                    "concessions_type": u.get("concessions_type"),
                    "concessions_value": u.get("concessions_value"),
                    "concessions_image_url": u.get("concessions_image_url"),
                    "unit_labels": [],
                }
            entry["unit_labels"].append(u.get("unit_or_floorplan_label"))
        records.extend(by_text.values())

    out_path.write_text(json.dumps(records, indent=1, ensure_ascii=False))
    sidecar_props = {r["property_objectID"] for r in records}
    rows = sum(len(r["unit_labels"]) for r in records)
    print(f"input: {scrape.name}")
    print(f"{rows} non-empty concession rows -> {len(records)} distinct pairs "
          f"-> {out_path.name} ({out_path.stat().st_size:,} B)")
    print(f"properties in sidecar: {len(sidecar_props)} | "
          f"properties with non-empty concessions_raw in source: {len(source_props)}")
    if sidecar_props != source_props:
        print(f"LOSSY: {sorted(source_props - sidecar_props)}")
    else:
        print("lossless: every property with concession text is represented")


if __name__ == "__main__":
    main()
