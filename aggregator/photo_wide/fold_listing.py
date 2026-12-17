"""Fold the listing-site photo pile into photos_wide.json (Elijah approved 2026-12-17, see ../listing_pile_ok_2026-12-17.json).
Every photo keeps listing_site: true, so the site transfer can label or filter them. Idempotent: dedupes by normalised src.
Listing photos go AFTER the building's own/allowed photos; an outside listing shot leads only when the building has none."""
import json, re, pathlib
DATA = pathlib.Path.home() / "FML_rebuild/data"
import os
CAMPUSES = (os.environ.get("CAMPUSES") or "florida uiuc minnesota purdue fiu washington nyu penn_state michigan_state").split()
def norm(u): return re.sub(r"^https?://(www\.)?", "", u.split("?")[0].split("#")[0]).lower().rstrip("/")
tot = 0
for c in CAMPUSES:
    pf = DATA / c / "private/photos_listing_pile.json"
    if not pf.exists(): continue
    L = json.load(open(pf))["buildings"]; f = DATA / c / "photos_wide.json"; D = json.load(open(f)) if f.exists() else {}
    held = {b["objectID"] for b in json.load(open(DATA / c / "out/buildings.json")) if b.get("publish_hold")}
    n = nb = 0
    for oid, v in L.items():
        have = {norm(g["src"]) for g in D.get(oid, [])}
        add = []
        for x in v:
            if norm(x["src"]) in have: continue
            have.add(norm(x["src"])); add.append({**x, "listing_site": True})
        if not add: continue
        cur = D.get(oid, [])
        if cur and any(g.get("outside") for g in cur):
            for a in add: a["outside"] = False
        D[oid] = cur + add; n += len(add); nb += 1
    json.dump(D, open(f, "w"), indent=1, ensure_ascii=False); tot += n
    print(c, "listing photos folded", n, "into", nb, "buildings")
print("total", tot)
