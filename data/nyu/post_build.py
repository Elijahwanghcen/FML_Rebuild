"""Run after build_json.py: price_status from the latest refresh, not the first scan; out/units.json = the latest refresh."""
import json, glob, collections
from pathlib import Path
D = Path(__file__).resolve().parent; f = sorted(glob.glob(str(D / "out/units_20*.json")))[-1]
cfg = {p["objectID"] for p in json.loads((D / "listing_config.json").read_text())["properties"]}; U = {}; A = json.loads(Path(f).read_text())
for u in A: U.setdefault(u["property_objectID"], []).append(u)
p = D / "out/buildings.json"; B = json.loads(p.read_text())
for b in B:
    r = U.get(b["objectID"], []); b["price_status"] = "listed" if any(u.get("price_min") is not None for u in r) else "not_publicly_listed" if r or b["objectID"] in cfg else "not_scraped"
p.write_text(json.dumps(B, indent=1)); (D / "out/units.json").write_text(json.dumps(A, indent=1))
print(Path(f).name, len(A), "rows", dict(collections.Counter(b["price_status"] for b in B)), "held", sum(1 for b in B if b.get("publish_hold")))
