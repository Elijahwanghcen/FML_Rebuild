"""Merge one-off Claude in Chrome captures into a campus's source data (2026-12-17).

The 12 sites in data/_orchestration/chrome_capture_2026-12-17/ show a bot check to automated visits (plain HTTP and the
scrape Chrome) but open normally in Elijah's own Chrome, so each was read once there with Claude in Chrome (runbook
"Blocked sites" step 6, frozen rescue). One file per building: <campus>__<objectID>.json with plans
[name, beds, baths, sqft, price_min, price_max, per_bed], amen [stated items], photos [paths], site, pages, note.

  rents      -> rows appended to the latest out/units_*.json (adapter chrome_capture, price_basis "advertised_from",
                rows for that building from an earlier capture replaced). Backup cache/units.before_capture.json.
  amenities  -> raw/<id>/amenities.html (the stated list) + meta.json pages, then enrich_amenities.extract, only when
                the building has no amenities yet. Patches out/amenities.json + n_amenities.
  hold       -> publish_hold cleared when its reason was only "bot check, not read" (kept as publish_hold_before), in
                out/buildings.json AND roster_enrich.json / holds.json (where rebuilds read it from).
  MFTE / MHA / income-restricted plan rows are skipped (PLAYBOOK Part 2 section 4).
  photos     -> NOT merged here: chrome_photos.py downloads, size-checks and sheets them for the eye check.

These sites still refuse the weekly refresh, so their numbers stay as captured until the next capture (frozen).

  python3 chrome_capture_merge.py [--dry]
"""
import glob, json, re, shutil, sys
from pathlib import Path

from common import campus as campus_cfg
import enrich_amenities as EA

DATA = Path(__file__).resolve().parent.parent / "data"
CAP = DATA / "_orchestration" / "chrome_capture_2026-12-17"
DAY = "2026-12-17"
BOTHOLD = re.compile(r"bot check|automated visits", re.I)


def main(dry=False):
    log = []
    for f in sorted(CAP.glob("*__*.json")):
        c, oid = f.stem.split("__", 1)
        d = json.loads(f.read_text())
        cfg = campus_cfg(c)
        cd = cfg["dir"]
        B = json.loads((cd / "out/buildings.json").read_text())
        b = next((x for x in B if x["objectID"] == oid), None)
        if not b:
            log.append({"id": f.stem, "status": "no such building"}); continue
        e = {"id": f"{c}/{oid}"}
        fp = next((p for p in d.get("pages", []) if re.search(r"floor", p, re.I)), d.get("rent_source") or d["site"])
        # rents
        rows = [p for p in d["plans"] if p[4]]
        if rows:
            uf = sorted(glob.glob(str(cd / "out/units_*.json")))[-1]
            U = json.loads(Path(uf).read_text())
            U = [u for u in U if not (u.get("property_objectID") == oid and u.get("adapter") == "chrome_capture")]
            for i, (name, beds, baths, sqft, lo, hi, per) in enumerate(d["plans"]):
                if not lo or re.search(r"\b(MFTE|MHA|income[- ]restricted|affordable)\b", name, re.I):
                    continue   # income-limited rows are dropped (PLAYBOOK Part 2 section 4, "Income-limited rows")
                U.append({"objectID": f"{oid}__cc{i}", "property_objectID": oid, "name": name, "beds": beds,
                          "baths": baths, "sqft": sqft, "price_min": lo, "price_max": hi or lo,
                          "price_label": f"${lo:,}" + (f" - ${hi:,}" if hi and hi != lo else ""),
                          "rent_basis": "per_bed" if per else "per_unit", "availability": None,
                          "concession": None, "base_rent": lo, "total_price_with_mandatory_fees": None,
                          "price_basis": "advertised_from", "source_url": fp, "source_type": "first_party_site",
                          "adapter": "chrome_capture", "scraped_at": DAY,
                          "note": ("income-restricted (MFTE) rate; " if "MFTE" in name else "") + "captured once in Claude in Chrome; site blocks automated refresh"})
            e["priced_plans"] = len(rows)
            if not dry:
                bk = cd / "cache/units.before_capture.json"
                if not bk.exists():
                    shutil.copy(uf, bk)
                Path(uf).write_text(json.dumps(U, indent=1))
        # amenities
        A = json.loads((cd / "out/amenities.json").read_text())
        Ai = {x["objectID"]: x for x in A}
        if d.get("amen") and not any((Ai.get(oid) or {}).get("features", {}).values()):
            url = next((p for p in d.get("pages", []) if re.search(r"amenit|feature", p, re.I)), d["site"])
            if not dry:
                rd = cd / "raw" / oid
                rd.mkdir(parents=True, exist_ok=True)
                html = "<html><body><h1>Amenities</h1><ul>" + "".join(f"<li>{a}</li>" for a in d["amen"]) + "</ul></body></html>"
                (rd / "amenities_capture.html").write_text(html)
                mp = rd / "meta.json"
                meta = json.loads(mp.read_text()) if mp.exists() else {"slug": oid}
                if mp.exists() and not (rd / "meta.before_capture.json").exists():
                    shutil.copy(mp, rd / "meta.before_capture.json")
                old = {k: u for k, u in (meta.get("pages") or {}).items() if (rd / f"{k}.html").exists()}
                meta.update({"status": "ok", "seed": d["site"], "pages": {**old, "amenities_capture": url}, "method": "chrome_capture_" + DAY})
                mp.write_text(json.dumps(meta, indent=1))
                ap = rd / "amenities.json"
                if ap.exists():
                    shutil.move(ap, rd / "amenities.before_capture.json")
                r = EA.extract(cfg, oid)
                e["amenities"] = r.get("n", 0)
                if r.get("n"):
                    if not (cd / "cache/amenities.before_capture.json").exists():
                        shutil.copy(cd / "out/amenities.json", cd / "cache/amenities.before_capture.json")
                    if oid in Ai:
                        Ai[oid].update({"features": r["features"], "amenities": r["amenities"], "amenity_data": "ok"})
                    else:
                        A.append({"objectID": oid, "features": r["features"], "amenities": r["amenities"], "amenity_data": "ok"})
                    (cd / "out/amenities.json").write_text(json.dumps(A, indent=1))
                    b["n_amenities"] = r["n"]
        # hold
        if b.get("publish_hold") and BOTHOLD.search(str(b["publish_hold"])) and rows:
            e["hold_cleared"] = b["publish_hold"]
            b["publish_hold_before"] = b.pop("publish_hold")
            # the hold is regenerated from roster_enrich.json (and michigan_state/holds.json) on rebuild: clear it there too
            if not dry:
                from enrich_site import slugify
                rf = cd / "roster_enrich.json"
                if rf.exists():
                    if not (cd / "cache/roster_enrich.before_capture.json").exists():
                        shutil.copy(rf, cd / "cache/roster_enrich.before_capture.json")
                    R = json.loads(rf.read_text())
                    for r in R:
                        if slugify(r.get("canonical_name", "")) == oid and r.get("publish_hold"):
                            r["publish_hold_before"] = r.pop("publish_hold"); r["hold_cleared"] = f"{DAY} read once in Claude in Chrome"
                    rf.write_text(json.dumps(R, indent=1))
                hf = cd / "holds.json"
                if hf.exists():
                    H = json.loads(hf.read_text()); H.pop(oid, None); hf.write_text(json.dumps(H, indent=1))
        if not dry:
            if not (cd / "cache/buildings.before_capture.json").exists():
                shutil.copy(cd / "out/buildings.json", cd / "cache/buildings.before_capture.json")
            (cd / "out/buildings.json").write_text(json.dumps(B, indent=1))
        log.append(e)
        print(e, flush=True)
    if not dry:
        (CAP / "merge_log.json").write_text(json.dumps(log, indent=1))


if __name__ == "__main__":
    main("--dry" in sys.argv)
