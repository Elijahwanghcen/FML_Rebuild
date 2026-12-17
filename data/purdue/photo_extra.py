"""Second rung for buildings with fewer than 3 photos: AppFolio 'medium' images (288x384) exist as 'large'; and photos with a plain
border (sky) that the gate calls plan_like are shown for a look by eye. Writes photo_extra.json {id: [{src,title,w,h,verdict}]} ."""
import json, sys, re, io, subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator"))
import building_photos as BP, plan_images as PI
P = json.load(open(D / "out/photos.json")); B = {b["objectID"]: b for b in json.load(open(D / "out/buildings.json"))}
SKIP = re.compile(r"logo|white|transparent|open-graph|ctc-meta|youtube|Weida\+copy|favicon|icon|badge|map|placeholder", re.I)
def one(k):
    d = D / "raw" / k; m = d / "meta.json"; m = json.load(open(m)) if m.exists() else {}
    have = {g["src"] for g in (P.get(k) or {}).get("gallery", [])}; out = []; seen = set()
    if not d.exists(): return k, out
    for src, alt, page in BP.candidates(d, m, B[k]["website_url"])[:26]:
        s = re.sub(r"(appfolio\.com/.+)/(?:medium|small)\.", r"\1/large.", src); base = re.sub(r"-\d+w\.", ".", s)
        if SKIP.search(s) or s in have or base in seen or not s.startswith("http"): continue
        g = PI.image_gate(s)
        if not g.get("ok"): continue
        w, h = g["w"], g["h"]
        if w < 500 or h < 300 or not 1 / 1.6 <= w / h <= 3.2: continue
        seen.add(base); out.append({"src": s, "title": BP.caption(alt, src, B[k]["canonical_name"]), "source_page": page, "w": w, "h": h, "verdict": g["verdict"]})
        if len(out) >= 8: break
    return k, out
ids = [k for k in B if len((P.get(k) or {}).get("gallery") or []) < 3]
with ThreadPoolExecutor(6) as ex: R = {k: v for k, v in ex.map(one, ids) if v}
json.dump(R, open(D / "photo_extra.json", "w"), indent=1); print(len(ids), "short;", len(R), "with extra candidates", sum(map(len, R.values())))
