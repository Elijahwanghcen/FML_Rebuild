"""Last photo step: remove eye-check drops from out/photos.json, fix covers, count, and give a reason for every building under 3 photos (PLAYBOOK Part 2 5e)."""
import json, collections
from pathlib import Path
D = Path(__file__).resolve().parent; P = json.loads((D / "out/photos.json").read_text()); dr = set(json.loads((D / "photo_drops.json").read_text())); cfg = {p["objectID"]: p for p in json.loads((D / "listing_config.json").read_text())["properties"]}
B = {b["objectID"]: b for b in json.loads((D / "out/buildings.json").read_text())}; import re
MAN = json.loads((D / "photo_manual.json").read_text()) if (D / "photo_manual.json").exists() else {}   # photos picked by file name from a page shared by sister buildings, eye-checked 12-16
for k, L in MAN.items():
    if not P.get(k, {}).get("gallery"): P[k] = {"cover": None, "gallery": L, "check_by_eye": True}
for k, v in P.items():
    v["gallery"] = [g for g in v["gallery"] if g["src"] not in dr][:5]; e = [g for g in v["gallery"] if re.search(r"exterior|building|facade|outside|entrance", g["title"], re.I)]; v["cover"] = (e or v["gallery"] or [{"src": None}])[0]["src"]; v.pop("reason", None)
    if len(v["gallery"]) < 3:
        u = (B.get(k, {}).get("website_url") or ""); be = cfg.get(k, {})
        ap = be and "appfolio" in json.dumps(be); h = (B.get(k, {}).get("publish_hold") or "")
        v["reason"] = ("only " + str(len(v["gallery"])) + " real photo(s) of this building on its own or its manager's page" if v["gallery"] else "own site shows automated visits a check; not read" if "check" in h else "manager's portal has no unit listed here today, so no unit photos" if ap
                       else "site shows only stock, portfolio or shared photos" if u or be else "no page of its own")
(D / "out/photos.json").write_text(json.dumps(P, indent=1, sort_keys=True)); c = collections.Counter("3+" if len(v["gallery"]) >= 3 else "1-2" if v["gallery"] else "0" for v in P.values()); print(dict(c), "photos", sum(len(v["gallery"]) for v in P.values())); print(collections.Counter(v["reason"] for v in P.values() if v.get("reason")))
