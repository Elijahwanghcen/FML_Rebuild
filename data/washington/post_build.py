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

# A spelling that two buildings share belongs to neither (Rate My Rent matching rule); their names carry the address instead.
import json as _j
from collections import defaultdict as _dd
from pathlib import Path as _P
_f = _P(__file__).resolve().parent / "out" / "buildings.json"
_d = _j.load(open(_f)); _b = _d if isinstance(_d, list) else _d["buildings"]
_w = _dd(set)
for _x in _b:
    for _a in _x.get("aliases") or []:
        _w[_a.strip().lower()].add(_x["objectID"])
for _x in _b:
    _seen, _keep = set(), []
    for _a in _x.get("aliases") or []:
        _k = _a.strip().lower()
        if len(_w[_k]) == 1 and _k not in _seen:
            _keep.append(_a); _seen.add(_k)
    _x["aliases"] = _keep
_f.write_text(_j.dumps(_d, indent=1, ensure_ascii=False))
print("shared spellings removed:", sorted(k for k, v in _w.items() if len(v) > 1))
# sites that moved (the page first read is gone); found through the site's own menu 12-16
_mv = {"portage-bay-flats": "https://www.arboreal.management/properties/portage-bay-flats", "gilman-apartments-u-district-student-housing-lakeview": "https://www.udistrictstudenthousing.com/floor-plan-pages/lakeview---floor-plans"}
for _x in _b: _x["website_url"] = _mv.get(_x["objectID"], _x["website_url"])
_f.write_text(_j.dumps(_d, indent=1, ensure_ascii=False))

# 12-16 second search turn: hold text follows the double-check verdict
_V = {x["objectID"]: x["verdict"] for x in _j.loads((Path(__file__).resolve().parent / "double_check_results.json").read_text())}; _f = Path(__file__).resolve().parent / "out/buildings.json"; _d = _j.loads(_f.read_text())
for _b in _d:
    if (_b.get("publish_hold") or "").startswith("not_searched"): _b["publish_hold"] = "searched by name and address 2026-12-16: no public page of a manager or owner with a rent or layout" if _V.get(_b["objectID"]) in ("not_found", "manager_known_no_rent", "not_searched") else "manager's site shows automated visits a check, so it was not read; no rent or layout"
_f.write_text(_j.dumps(_d, indent=1, ensure_ascii=False))
