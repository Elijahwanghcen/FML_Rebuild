"""Turn a refresh's nested advertised_prices_<date>.json into the flat per-unit file the discrepancy updater reads.

Port of the transform step of FML_Data austin_leases_units/master/austin_leases_algolia_push.py (2026-11-30). Only the
format conversion came over: there is no Algolia push, backup or key handling here, because live updates go only through
the Rate My Rent MCP (tools/rmr-discrepancy-updater).

Rules kept from that script (they are load-bearing for the updater and the site):
  * canonical name: data/<campus>/publish/price_name_aliases.json first (value = list; one scrape -> many buildings),
    then the name without its trailing "(...)"; it must be a canonical_name in data/<campus>/publish/properties.csv.
    Any name that does not resolve stops the run: nothing unresolved is ever published.
  * property_objectID = slug of the canonical name (= the live listing id), unless
    data/<campus>/publish/catalog_object_ids.json pins that canonical name to an existing live id.
    UT has no rmr_ids.json. A new slug is a new building, so a rename stays on the old listing id.
  * unit objectID = <property>__<label-slug>[-<sqft>], ties broken by image then rent (content, never source order).
  * base_rent < 300 -> dropped to the .dropped file (parse error); academic-year label or > 6000 -> rent nulled, row kept.
  * occupancy from the label only: shared / private / unknown.
Address: the scrape's own address (FML_Data joined Google Places here; the updater does not use the address).

  python3 emit_flat_units.py <campus> [--scrape data/<campus>/out/advertised_prices_YYYY-MM-DD.json]
Writes data/<campus>/out/flat_units_YYYY-MM-DD.json and flat_units_YYYY-MM-DD.dropped.json.
"""
import argparse, csv, json, re, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MIN_RENT, MAX_RENT = 300, 6000
SHARED_RE = re.compile(r"\(shared\)|shared bedroom|double occ?u?pancy|\bshared\b", re.I)
PRIVATE_RE = re.compile(r"\(private|private bedroom|\bprivate\b", re.I)
NOT_MONTHLY_RE = re.compile(r"academic[- ]year|/yr\b", re.I)
PAREN_RE = re.compile(r"\s*\([^)]*\)\s*$")
RANGE_NUM_RE = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*-\s*\d+(?:\.\d+)?\s*$")
FIELD_ORDER = [
    "objectID", "property_objectID", "canonical_name", "address",
    "unit_label", "beds", "baths", "sqft", "occupancy",
    "base_rent", "total_price_with_mandatory_fees", "price_basis", "price_status",
    "availability", "concessions_type", "concessions_value",
    "layout_image_url", "source_type", "source_url", "scraped_ts",
]


def slugify(name):
    return re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")


def occupancy(label):
    return "shared" if SHARED_RE.search(label) else "private" if PRIVATE_RE.search(label) else "unknown"


def unit_ids(slug, units):
    groups = {}
    for u in units:
        base = slugify(u.get("unit_or_floorplan_label") or "")
        if u.get("sqft") not in (None, ""):
            base = f"{base}-{u['sqft']}"
        groups.setdefault(base, []).append(u)
    out = []
    for base, group in groups.items():
        group.sort(key=lambda u: ((u.get("layout_image_url") or ""),
                                  u["base_rent"] if isinstance(u.get("base_rent"), (int, float)) else -1))
        for i, u in enumerate(group):
            out.append((f"{slug}__{base}" if i == 0 else f"{slug}__{base}-{i + 1}", u))
    return out


def to_num(v, notes, slug, field):
    if v is None or isinstance(v, (int, float)):
        return v
    s = str(v).strip()
    if s.upper() == "S":
        return 0
    m = RANGE_NUM_RE.match(s)
    if m:
        n = float(m.group(1))
        return int(n) if n == int(n) else n
    try:
        n = float(s)
        return int(n) if n == int(n) else n
    except ValueError:
        notes.append(f"{slug}: {field} {v!r} -> None (unparseable)")
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("campus")
    ap.add_argument("--scrape")
    a = ap.parse_args()
    out_dir = ROOT / "data" / a.campus / "out"
    pub = ROOT / "data" / a.campus / "publish"
    scrape = Path(a.scrape) if a.scrape else (sorted(out_dir.glob("advertised_prices_*-*-[0-9][0-9].json")) or [None])[-1]
    if not scrape or not scrape.exists():
        sys.exit(f"no advertised_prices_*.json in {out_dir}: run refresh_listings.py first")
    if not (pub / "properties.csv").exists():
        sys.exit(f"{pub}/properties.csv missing: list the live canonical names first (docs/GROKBOT_HANDBOOK.md)")
    with (pub / "properties.csv").open() as f:
        master = {r["canonical_name"].strip() for r in csv.DictReader(f)}
    aliases = json.loads((pub / "price_name_aliases.json").read_text()) if (pub / "price_name_aliases.json").exists() else {}
    pinned_ids = {}
    ids_path = pub / "catalog_object_ids.json"
    if ids_path.exists():
        pinned_ids = {k: v for k, v in json.loads(ids_path.read_text()).items()
                      if not str(k).startswith("_") and isinstance(v, str) and v}
    props = json.loads(scrape.read_text())

    def targets(name):
        if name in aliases:
            return [t for t in aliases[name] if t in master]
        stem = PAREN_RE.sub("", name).strip()
        return [stem] if stem in master else []

    unresolved = sorted({p["property_name"] for p in props if not targets(p["property_name"])})
    if unresolved:
        print(f"{len(unresolved)} name(s) not in {pub}/properties.csv (add an alias or the building):")
        for n in unresolved:
            print("  -", n)
        sys.exit("REFUSING to write: unresolved canonical names")

    units, dropped, notes = [], [], []
    for p in props:
        for cname in targets(p["property_name"]):
            slug = pinned_ids.get(cname) or slugify(cname)
            base = {"property_objectID": slug, "canonical_name": cname, "address": p.get("address"),
                    "source_type": p.get("source_type"), "source_url": p.get("source_url"),
                    "scraped_ts": p.get("scraped_ts")}
            for oid, u in unit_ids(slug, p.get("units") or []):
                label = u.get("unit_or_floorplan_label") or ""
                rent = to_num(u.get("base_rent"), notes, slug, "base_rent")
                rec = dict(base, objectID=oid, unit_label=label,
                           beds=to_num(u.get("beds"), notes, slug, "beds"),
                           baths=to_num(u.get("baths"), notes, slug, "baths"),
                           sqft=to_num(u.get("sqft"), notes, slug, "sqft"),
                           occupancy=occupancy(label), base_rent=rent,
                           total_price_with_mandatory_fees=u.get("total_price_with_mandatory_fees"),
                           price_basis=u.get("price_basis"), price_status=u.get("price_status"),
                           availability=u.get("availability"), concessions_type=u.get("concessions_type"),
                           concessions_value=u.get("concessions_value"), layout_image_url=u.get("layout_image_url"))
                rec = {k: rec.get(k) for k in FIELD_ORDER}
                if NOT_MONTHLY_RE.search(label) or (isinstance(rent, (int, float)) and rent > MAX_RENT):
                    rec["base_rent"] = None
                    units.append(rec)
                elif isinstance(rent, (int, float)) and rent < MIN_RENT:
                    dropped.append(dict(rec, _drop_reason=f"base_rent {rent} < {MIN_RENT} (parse error)"))
                else:
                    units.append(rec)

    day = re.search(r"(\d{4}-\d{2}-\d{2})", scrape.name).group(1)
    (out_dir / f"flat_units_{day}.json").write_text(json.dumps(units, indent=1, ensure_ascii=True))
    (out_dir / f"flat_units_{day}.dropped.json").write_text(json.dumps(dropped, indent=1, ensure_ascii=True))
    dupes = [k for k, v in Counter(r["objectID"] for r in units + dropped).items() if v > 1]
    print(f"{scrape.name}: {len(units)} units kept, {len(dropped)} dropped, "
          f"{len({r['property_objectID'] for r in units})} buildings, duplicate ids: {dupes or 'none'}")
    print(f"with image: {sum(1 for r in units if r['layout_image_url'])}, "
          f"priced: {sum(1 for r in units if isinstance(r['base_rent'], (int, float)))}")
    for n in notes[:20]:
        print("  note:", n)
    print(f"-> data/{a.campus}/out/flat_units_{day}.json (feed to tools/rmr-discrepancy-updater, dry run first)")


if __name__ == "__main__":
    main()
