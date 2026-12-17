"""Elijah's final yes/no decisions, applied to every file of a campus. Run it last, after any rebuild (a rebuild can bring a dropped building back).

data/<campus>/decisions_final.json: {"drop": {objectID: why}, "merge": {source objectID: target objectID}, "release": [objectID, ...]}
  drop     leaves roster_final, roster_enrich, listing_config and out/ (buildings, units, prices, amenities, photos)
  merge    the source goes the same way; its name, aliases and street address become aliases of the target
  website  {objectID: {"url":, "type": "first_party_site"|"locator", "release": true|false}}: link found by a later search; release clears the hold of a
           building whose own manager's page describes it, rent or not
  release  publish_hold is cleared, only while the building has a rent in the newest dated units file
Safe to run twice. What was removed is kept in data/<campus>/decisions_removed.json.   python3 apply_decisions.py <campus>"""
import glob, json, sys
from collections import Counter
from pathlib import Path
from enrich_site import slugify

D = Path(__file__).resolve().parent.parent / "data" / sys.argv[1]
dec = json.loads((D / "decisions_final.json").read_text())
drop, merge, release = dec.get("drop") or {}, dec.get("merge") or {}, set(dec.get("release") or [])
site = dec.get("website") or {}
gone = set(drop) | set(merge)
read = lambda p: json.loads(p.read_text())
save = lambda p, d: p.write_text(json.dumps(d, indent=1, ensure_ascii=False))
bfile = D / "out" / "buildings.json"
B = read(bfile); by = {b["objectID"]: b for b in B}
unknown = [t for t in list(merge.values()) + list(release) if t not in by]
if unknown:
    raise SystemExit(f"not in buildings.json: {unknown}")
log = D / "decisions_removed.json"
kept = read(log) if log.exists() else {}
for k in gone & set(by):
    kept[k] = {"why": drop.get(k) or f"merged into {merge[k]}", "record": by[k]}
add = {}
for s, t in merge.items():
    r = (by.get(s) or kept[s]["record"])
    add.setdefault(t, []).extend([r["canonical_name"], *(r.get("aliases") or []), r["address"].split(",")[0]])
gone_names = {kept[k]["record"]["canonical_name"] for k in gone if k in kept}
units = sorted(glob.glob(str(D / "out" / "units_20*-[0-9][0-9].json")))
priced = {u["property_objectID"] for u in json.loads(Path(units[-1]).read_text()) if u.get("price_min")}
taken = Counter(a.lower() for b in B if b["objectID"] not in gone for a in [b["canonical_name"], *(b.get("aliases") or [])])


def fix(r, oid):
    for a in add.get(oid, []):
        have = {x.lower() for x in [r["canonical_name"], *(r.get("aliases") or [])]}
        if a.lower() not in have and not taken[a.lower()]:
            r["aliases"] = (r.get("aliases") or []) + [a]
    w = site.get(oid)
    if w:
        r["website_url"], r["website_source_type"] = w["url"], w["type"]
        if w.get("release"):
            r["publish_hold"] = None
    if oid in release and oid in priced:
        r["publish_hold"] = None
    return r


save(bfile, [fix(b, b["objectID"]) for b in B if b["objectID"] not in gone])
for f in ("roster_final.json", "roster_enrich.json"):
    R = read(D / f)
    save(D / f, [fix(r, slugify(r["canonical_name"])) for r in R if slugify(r["canonical_name"]) not in gone])
c = read(D / "listing_config.json")
c["properties"] = [p for p in c["properties"] if p["objectID"] not in gone]
save(D / "listing_config.json", c)
for f in [D / "out" / "units.json", Path(units[-1])]:
    if f.exists():
        save(f, [u for u in read(f) if u.get("property_objectID") not in gone])
for f in D.glob("out/advertised_prices_20*-[0-9][0-9].json"):
    save(f, [r for r in read(f) if r.get("objectID") not in gone and r.get("property_name") not in gone_names])
for f in ("amenities.json", "photos.json"):
    p = D / "out" / f
    if p.exists():
        d = read(p)
        save(p, {k: v for k, v in d.items() if k not in gone} if isinstance(d, dict) else [x for x in d if x.get("objectID") not in gone])
save(log, kept)
B = read(bfile)
print(sys.argv[1], "removed", len(gone), "| buildings", len(by), "->", len(B), "| held", sum(bool(b.get("publish_hold")) for b in B),
      "| not released (no rent):", sorted(release - priced))
