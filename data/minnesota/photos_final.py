"""Last photo step: remove eye-check drops from out/photos.json, fix covers, count, and give a reason for every building under 3 photos (PLAYBOOK Part 2 5e)."""
import json, collections
from pathlib import Path
D = Path(__file__).resolve().parent; P = json.loads((D / "out/photos.json").read_text()); dr = set(json.loads((D / "photo_drops.json").read_text())); cfg = {p["objectID"]: p for p in json.loads((D / "listing_config.json").read_text())["properties"]}
B = {b["objectID"]: b for b in json.loads((D / "out/buildings.json").read_text())}; import re
for k, v in P.items():
    v["gallery"] = [g for g in v["gallery"] if g["src"] not in dr][:5]; e = [g for g in v["gallery"] if re.search(r"exterior|building|facade|outside|entrance", g["title"], re.I)]; v["cover"] = (e or v["gallery"] or [{"src": None}])[0]["src"]; v.pop("reason", None)
    if len(v["gallery"]) < 3:
        u = (B.get(k, {}).get("website_url") or ""); be = cfg.get(k, {})
        v["reason"] = ("Google Sites picture links change on every load; 5 checked pictures saved in photo_check/msc" if k == "minnesota-students-cooperative" else "no website or manager page of its own" if not u and not be else "owner's site shows the same common photos for all four houses" if k in ("argyle-house", "tairrie-house", "fulton-townhomes") else "manager's page has one photo of this building" if len(v["gallery"]) else
                       "manager's portal has no unit listed here today, so no unit photos" if be and "appfolio" in json.dumps(be) else "site shows only stock, portfolio or shared photos" if u else "no page of its own")
(D / "out/photos.json").write_text(json.dumps(P, indent=1, sort_keys=True)); c = collections.Counter("3+" if len(v["gallery"]) >= 3 else "1-2" if v["gallery"] else "0" for v in P.values()); print(dict(c), "photos", sum(len(v["gallery"]) for v in P.values())); print(collections.Counter(v["reason"] for v in P.values() if v.get("reason")))
