"""Run after build_json.py: price_status in out/buildings.json from the latest refresh (out/units_<date>.json), not from the first-pass raw/<id>/listings.json."""
import json, glob
from pathlib import Path
D = Path(__file__).resolve().parent; f = sorted(glob.glob(str(D / "out/units_2026-*.json")))[-1]
cfg = {p["objectID"] for p in json.loads((D / "listing_config.json").read_text())["properties"]}; U = {}
for u in json.loads(Path(f).read_text()): U.setdefault(u["property_objectID"], []).append(u)
p = D / "out/buildings.json"; B = json.loads(p.read_text()); n = 0; import collections
for b in B:
    r = U.get(b["objectID"], []); s = "listed" if any(u.get("price_min") is not None for u in r) else "not_publicly_listed" if r or b["objectID"] in cfg else "not_scraped"
    n += s != b["price_status"]; b["price_status"] = s
p.write_text(json.dumps(B, indent=1)); print(Path(f).name, "price_status changed", n, dict(collections.Counter(b["price_status"] for b in B)))
