"""Compare a Rebuild refresh with an FML_Data run.py scrape of the same day, building by building.

  python3 compare_runs.py <fml advertised_prices_DATE.json> <rebuild data/<campus>/out/advertised_prices_DATE.json>
        [--units data/<campus>/out/units_DATE.json] [--md out.md]

Per building: rows, priced rows, rows with a layout image, distinct layout images. Buildings are matched on the
property name (Rebuild's locked buildings keep the FML_Data property_name). --units adds Rebuild-only buildings (not
locked, so not in the legacy file). Verdict per building: same / rebuild_better / fml_better / only_fml / only_rebuild.
"Better" = more priced rows, then more imaged rows, then more rows.
"""
import argparse, json
from pathlib import Path


def stats(units, img_key="layout_image_url", rent_key="base_rent"):
    priced = [u for u in units if isinstance(u.get(rent_key), (int, float)) or str(u.get(rent_key) or "").replace(".", "").isdigit()]
    imgs = [u.get(img_key) for u in units if u.get(img_key)]
    return {"rows": len(units), "priced": len(priced), "imaged": len(imgs), "images": len(set(imgs))}


def load_nested(p):
    out = {}
    for prop in json.loads(Path(p).read_text()):
        s = out.setdefault(prop["property_name"], {"units": [], "status": prop.get("status")})
        s["units"] += prop.get("units") or []
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fml")
    ap.add_argument("rebuild")
    ap.add_argument("--units")
    ap.add_argument("--md")
    a = ap.parse_args()
    F, R = load_nested(a.fml), load_nested(a.rebuild)
    extra = {}
    if a.units:
        cfg = json.loads((Path(a.units).parent.parent / "listing_config.json").read_text())["properties"]
        unlocked = {c["objectID"] for c in cfg if not c.get("locked")}
        for u in json.loads(Path(a.units).read_text()):
            pid = u.get("property_objectID")
            if pid in unlocked:
                u = dict(u, base_rent=u.get("base_rent") if u.get("base_rent") not in ("", None) else u.get("price_min"))
                extra.setdefault(pid, {"units": []})["units"].append(u)
    names = sorted(set(F) | set(R))
    lines, tot, verdicts = [], {"fml": stats([]), "rebuild": stats([])}, {}
    for n in names:
        f = stats(F[n]["units"]) if n in F else None
        r = stats(R[n]["units"]) if n in R else None
        if f is None:
            v = "only_rebuild"
        elif r is None:
            v = "only_fml"
        else:
            kf, kr = (f["priced"], f["imaged"], f["rows"]), (r["priced"], r["imaged"], r["rows"])
            v = "same" if kf == kr else "rebuild_better" if kr > kf else "fml_better"
        verdicts[v] = verdicts.get(v, 0) + 1
        for side, s in (("fml", f), ("rebuild", r)):
            if s:
                for k in s:
                    tot[side][k] += s[k]
        fs = f or {"rows": "-", "priced": "-", "imaged": "-", "images": "-"}
        rs = r or {"rows": "-", "priced": "-", "imaged": "-", "images": "-"}
        lines.append(f"| {n} | {fs['rows']} / {rs['rows']} | {fs['priced']} / {rs['priced']} | "
                     f"{fs['imaged']} / {rs['imaged']} | {fs['images']} / {rs['images']} | {v} |")
    ex = {"rows": 0, "priced": 0, "imaged": 0, "images": 0}
    for n, b in extra.items():
        s = stats(b["units"])
        for k in s:
            ex[k] += s[k]
    head = [f"# FML_Data vs Rebuild: {Path(a.fml).name} vs {Path(a.rebuild).name}", "",
            "| | FML_Data | Rebuild (locked buildings) |", "|---|---|---|"]
    for k in ("rows", "priced", "imaged", "images"):
        head.append(f"| {k} | {tot['fml'][k]} | {tot['rebuild'][k]} |")
    head += ["", f"Buildings: {len(F)} FML_Data, {len(R)} Rebuild locked. Verdicts: "
             + ", ".join(f"{k} {v}" for k, v in sorted(verdicts.items())), ""]
    if extra:
        head += [f"Rebuild-only (not locked) buildings: {len(extra)} with {ex['rows']} rows, {ex['priced']} priced, "
                 f"{ex['imaged']} imaged.", ""]
    head += ["| Building | rows F / R | priced F / R | imaged F / R | distinct images F / R | verdict |",
             "|---|---|---|---|---|---|"]
    order = {"fml_better": 0, "only_fml": 1, "rebuild_better": 2, "only_rebuild": 3, "same": 4}
    lines.sort(key=lambda l: order[l.rsplit("|", 2)[-2].strip()])
    text = "\n".join(head + lines) + "\n"
    if a.md:
        Path(a.md).write_text(text)
    print("\n".join(head[:12]))
    for l in lines:
        if "fml_better" in l or "only_fml" in l:
            print(l)


if __name__ == "__main__":
    main()
