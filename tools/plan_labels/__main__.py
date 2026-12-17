"""Plan labels: every floor plan name the scrapes have seen, for Rate My Rent's display-name cleaner.

The site shows "2 bed / 2 bath C, loft, private bedroom" for a feed name like
"25th W: 2 Bed - 2 Bath C Premium w/Loft Private Bedroom [Per Installment/Person]" (rate-my-rent
shared/plan-names.ts). It cleans at render time, so nothing here is published and no stored name changes.
This tool keeps the label list the cleaner is checked against, and lists names a refresh sees for the first time.

  python3 -m tools.plan_labels export            # rewrite data/plan_labels/labels.json from every campus
  python3 -m tools.plan_labels new ut_austin     # labels in the latest units file not yet in labels.json (markdown)
  python3 -m tools.plan_labels new ut_austin --json data/plan_labels/new_ut_austin.json

Then, in rate-my-rent:
  node scripts/plan-names-report.mjs ../FML_rebuild/data/plan_labels/labels.json > /tmp/report.md
  node scripts/plan-names-report.mjs ../FML_rebuild/data/plan_labels/new_ut_austin.json
"""
import argparse
import glob
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "plan_labels" / "labels.json"
UT_LIVE = ROOT / "tools" / "rmr-discrepancy-updater" / "live"   # gitignored; the UT site's own names when present


def latest_units(campus_dir):
    files = sorted(glob.glob(str(campus_dir / "out" / "units_20*.json")))
    return Path(files[-1]) if files else None


def buildings(campus_dir):
    """objectID -> {building, aliases} from the campus's listing config."""
    cfg = campus_dir / "listing_config.json"
    if not cfg.exists():
        return {}
    data = json.loads(cfg.read_text())
    props = data.get("properties", []) if isinstance(data, dict) else data
    out = {}
    for p in props:
        aliases = p.get("aliases") or []
        out[p["objectID"]] = {"building": p.get("property_name") or p["objectID"],
                              "aliases": [a for a in aliases if isinstance(a, str)]}
    return out


def scraped(campus_dir):
    """{objectID: set(labels)} from the latest units file."""
    units = latest_units(campus_dir)
    found = {}
    if not units:
        return found, None
    for r in json.loads(units.read_text()):
        name = (r.get("name") or "").strip()
        if name and not name.startswith("("):          # "(no public pricing on site)" placeholders are not plans
            found.setdefault(r.get("property_objectID"), set()).add(name)
    return found, units


def ut_live():
    """{slug: (building, set(unit_label))} from the UT updater's saved live buildings."""
    out = {}
    for f in sorted(UT_LIVE.glob("*.json")) if UT_LIVE.exists() else []:
        if f.name.startswith("_"):
            continue
        d = json.loads(f.read_text())
        b = d.get("building") or {}
        plans = d.get("floor_plans") or {}
        plans = plans.values() if isinstance(plans, dict) else plans
        labels = {(p.get("unit_label") or "").strip() for p in plans if isinstance(p, dict)}
        out[f.stem] = (b.get("canonical_name") or f.stem, [a for a in b.get("aliases") or [] if isinstance(a, str)],
                       {x for x in labels if x})
    return out


def collect():
    campuses = {}
    for campus_dir in sorted(p for p in (ROOT / "data").iterdir() if (p / "listing_config.json").exists()):
        names = buildings(campus_dir)
        found, _ = scraped(campus_dir)
        rows = {}
        for oid, labels in found.items():
            meta = names.get(oid, {"building": oid, "aliases": []})
            rows[oid] = {**meta, "labels": sorted(labels)}
        if campus_dir.name == "ut_austin":
            for slug, (name, aliases, labels) in ut_live().items():
                row = rows.setdefault("live:" + slug, {"building": name, "aliases": aliases, "labels": []})
                row["labels"] = sorted(set(row["labels"]) | labels)
        if rows:
            campuses[campus_dir.name] = dict(sorted(rows.items()))
    return campuses


def known():
    if not OUT.exists():
        return set()
    return {(c, b["building"], l) for c, rows in json.loads(OUT.read_text())["campuses"].items()
            for b in rows.values() for l in b["labels"]}


def cmd_export(_):
    campuses = collect()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    total = sum(len(b["labels"]) for rows in campuses.values() for b in rows.values())
    OUT.write_text(json.dumps({"generated_at": datetime.now().isoformat(timespec="seconds"),
                               "campuses": campuses}, indent=1, ensure_ascii=False) + "\n")
    print(f"{total} labels, {sum(len(r) for r in campuses.values())} buildings, {len(campuses)} campuses -> {OUT.relative_to(ROOT)}")


def cmd_new(args):
    campus_dir = ROOT / "data" / args.campus
    seen = known()
    names = buildings(campus_dir)
    found, units = scraped(campus_dir)
    rows = {}
    for oid, labels in sorted(found.items()):
        meta = names.get(oid, {"building": oid, "aliases": []})
        fresh = sorted(l for l in labels if (args.campus, meta["building"], l) not in seen)
        if fresh:
            rows[oid] = {**meta, "labels": fresh}
    count = sum(len(r["labels"]) for r in rows.values())
    if args.json:
        Path(args.json).write_text(json.dumps({"generated_at": datetime.now().isoformat(timespec="seconds"),
                                               "campuses": {args.campus: rows}}, indent=1, ensure_ascii=False) + "\n")
    print(f"## Plan names seen for the first time ({count})\n")
    if not units:
        print("No units file.")
        return
    print(f"From `{units.relative_to(ROOT)}` against `{OUT.relative_to(ROOT)}`. Check how the site shows them "
          "(rate-my-rent `scripts/plan-names-report.mjs`), then run `python3 -m tools.plan_labels export`.\n")
    for oid, r in rows.items():
        for l in r["labels"]:
            print(f"- {r['building']}: `{l}`")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m tools.plan_labels")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("export").set_defaults(fn=cmd_export)
    n = sub.add_parser("new")
    n.add_argument("campus")
    n.add_argument("--json")
    n.set_defaults(fn=cmd_new)
    args = ap.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
