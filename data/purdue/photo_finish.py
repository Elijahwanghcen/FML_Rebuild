"""Apply the eye check of the contact sheets: drop bad photos, near-duplicates and photos shared by another building, refill from
later candidates, keep 5. DROPS indexes refer to the first run (cache/photos_first.json). python3 photo_finish.py"""
import json, sys, hashlib, io, subprocess, collections
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator"))
import building_photos as BP
T = D / "cache/photo_sheets/t"
DROPS = {"226-s-grant": [0], "231-flats": [0, 1], "248-s-chauncey": [4], "anvil-38-apartments": [0, 1, 2, 3, 4], "alight-west-lafayette": [3], "compass-flats": [1, 2, 3, 4], "campus-edge-on-pierce": [1],
 "district-1869": [4], "faith-west-apartments": [0, 1], "fowler-apartments": [4], "franklin-park": [0, 1, 2], "happy-hollow-apartments": [0, 1, 2], "university-crossing": [0, 1, 2], "mccormick-manor": [3, 4], "lark-west-lafayette": [1],
 "odyssey-apartments": [3, 4], "rambler-riverfront": [0, 3], "redwood-lafayette": [1], "rise-on-chauncey": [0], "salem-courthouse": [0, 1], "andrew-place-commons": [0], "trailside-flats": [0], "the-standard-at-west-lafayette": [1, 2, 4],
 "the-vibe-at-paramount": [2, 3], "verve-west-lafayette": [4], "victory-on-salisbury": [1], "westridge-flats": [0], "winfield-farms": [1], "the-icon": [1, 2, 3], "sunrise-ii": [4], "the-mason": [4]}
MORE = json.load(open(D / "photo_drops_more.json")) if (D / "photo_drops_more.json").exists() else {}   # {building: [src, ...]} from the second look
COVER = json.load(open(D / "photo_covers.json")) if (D / "photo_covers.json").exists() else {}
F = json.load(open(D / "cache/photos_first.json")); B = {b["objectID"]: b for b in json.load(open(D / "out/buildings.json"))}
def h(u):
    f = T / (hashlib.md5(u.encode()).hexdigest() + ".jpg")
    if not f.exists():
        b = subprocess.run(["curl", "-sL", "-m", "40", "-A", "Mozilla/5.0 (Macintosh) Chrome/140", u], capture_output=True).stdout
        try: im = Image.open(io.BytesIO(b)).convert("RGB"); im.thumbnail((236, 158)); im.save(f, quality=75)
        except Exception: return None
    p = list(Image.open(f).convert("L").resize((9, 8)).getdata()); return sum((p[r * 9 + c] > p[r * 9 + c + 1]) << (r * 8 + c) for r in range(8) for c in range(8))
near = lambda a, b: bin(a ^ b).count("1") <= 4
owners = collections.defaultdict(set)
for k, v in F.items():
    for g in v["gallery"]: owners[h(g["src"])].add(k)
corner = h(F["the-muinzer-building"]["gallery"][0]["src"])
bad = {k: {h(F[k]["gallery"][i]["src"]) for i in ix} for k, ix in DROPS.items()}
for k, us in MORE.items(): bad.setdefault(k, set()).update(h(u) for u in us)
def fin(k):
    v = F[k]; hs = [h(g["src"]) for g in v["gallery"]]
    dup = any(a is not None and b is not None and near(a, b) for i, a in enumerate(hs) for b in hs[:i])
    if not (k in bad or dup or None in hs or (corner in hs and k != "the-muinzer-building")) : return k, v
    r = BP.pick(k, B[k], D / "raw" / k, 14)[1]; keep, seen = [], []
    for g in r["gallery"]:
        x = h(g["src"])
        if x is None or any(near(x, s) for s in seen) or any(b is not None and near(x, b) for b in bad.get(k, ())) or (near(x, corner) and k != "the-muinzer-building"): continue
        seen.append(x); keep.append(g)
    r["gallery"] = keep[:5]; r["cover"] = (keep or [{"src": None}])[0]["src"]; r["changed"] = True; return k, r
with ThreadPoolExecutor(6) as ex: R = dict(ex.map(fin, F))
EX = json.load(open(D / "photo_extra_ok.json")) if (D / "photo_extra_ok.json").exists() else {}      # second rung, looked at by eye
for k, gs in EX.items():
    r = R.setdefault(k, {"gallery": [], "candidates": len(gs), "check_by_eye": True}); seen = [h(g["src"]) for g in r["gallery"]]
    for g in gs:
        x = h(g["src"])
        if len(r["gallery"]) < 5 and x is not None and not any(s is not None and near(x, s) for s in seen): seen.append(x); r["gallery"].append(g)
    r["cover"] = r["gallery"][0]["src"]
for k, u in COVER.items():
    if k in R:
        g = R[k]["gallery"]; i = next((i for i, x in enumerate(g) if x["src"] == u), None)
        if i: g.insert(0, g.pop(i))
        R[k]["cover"] = g[0]["src"] if g else None
for v in R.values():
    if v["gallery"] and v["cover"] not in {g["src"] for g in v["gallery"]}: v["cover"] = v["gallery"][0]["src"]
ch = [k for k, v in R.items() if v.pop("changed", 0)]
(D / "out/photos.json").write_text(json.dumps(R, indent=1, sort_keys=True)); (D / "cache/photo_changed.txt").write_text(" ".join(ch))
n = [len(v["gallery"]) for v in R.values()]; print("changed", len(ch), "| 3+:", sum(x >= 3 for x in n), "1-2:", sum(0 < x < 3 for x in n), "0:", sum(x == 0 for x in n) + len(B) - len(R))
