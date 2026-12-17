"""Apply the eye check of photo_check/ (2026-12-16): drop bad photos, near-duplicates and photos of a sister building; refill from the
building's own later candidates (NOFILL: shared manager page, so no refill). Index = place in cache/photos_first.json. Idempotent."""
import json, sys, hashlib, io, subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator"))
import building_photos as BP
T = D / "cache/photo_t"; T.mkdir(exist_ok=True)
DROPS = {"beaumont": [0, 1], "midtown-apartments": [0, 1], "prudden-place": [0, 1], "cedar-creek-apartments": [4], "fountain-place-apartments": [4], "cedarview-east": [1, 3], "cedarview-west": [1], "club-meridian-apartments": [0],
 "landmark-on-grand-river": [0, 2, 3, 4], "marketplace-apartments": [4], "norwood-apartments": [1], "the-uptowne-apartments": [1], "129-gunson-street-apartments": [1], "225-division-street-apartments": [0], "provident-place": [0, 1], "the-venue": [0, 1],
 "the-cottages-east-lansing": [0, 1, 2], "victory-on-abbot": [0, 2, 3], "victory-studios": [0, 1, 3, 4], "victory-on-burcham": [0, 1, 2]}
NOFILL = {"129-gunson-street-apartments", "225-division-street-apartments", "provident-place", "the-venue", "the-cottages-east-lansing", "victory-on-abbot", "victory-studios", "victory-on-burcham", "cedarview-east", "cedarview-west", "norwood-apartments", "the-uptowne-apartments"}
MORE = json.load(open(D / "photo_drops_more.json")) if (D / "photo_drops_more.json").exists() else {}
F = json.load(open(D / "cache/photos_first.json")); B = {b["objectID"]: b for b in json.load(open(D / "out/buildings.json"))}
def h(u):
    f = T / (hashlib.md5(u.encode()).hexdigest() + ".jpg")
    if not f.exists():
        b = subprocess.run(["curl", "-sL", "-m", "40", "-A", "Mozilla/5.0 (Macintosh) Chrome/140", u], capture_output=True).stdout
        try: im = Image.open(io.BytesIO(b)).convert("RGB"); im.thumbnail((236, 158)); im.save(f, quality=75)
        except Exception: return None
    p = list(Image.open(f).convert("L").resize((9, 8)).getdata()); return sum((p[r * 9 + c] > p[r * 9 + c + 1]) << (r * 8 + c) for r in range(8) for c in range(8))
near = lambda a, b: bin(a ^ b).count("1") <= 5
def clean(gs, bad, late=()):
    keep, seen = [], []
    for g in gs:
        x = h(g["src"])
        if x is None or any(near(x, s) for s in seen) or any(b is not None and near(x, b) for b in bad): continue
        seen.append(x); keep.append(g)
    return [g for g in keep[:5] if g["src"] not in late]      # late = bad refills seen on the second sheet: dropped, not replaced
def fin(k):
    v = F[k]; bad = [h(v["gallery"][i]["src"]) for i in DROPS.get(k, []) if i < len(v["gallery"])]
    keep = clean(v["gallery"], bad)
    if len(keep) < min(5, len(v["gallery"])) and k not in NOFILL: keep = clean(v["gallery"] + BP.pick(k, B[k], D / "raw" / k, 14)[1]["gallery"], bad, MORE.get(k, []))
    r = dict(v, gallery=keep, cover=(next((g["src"] for g in keep if g["src"] == v["cover"]), None) or (keep or [{"src": None}])[0]["src"])); r["_c"] = [g["src"] for g in keep] != [g["src"] for g in v["gallery"]]; return k, r
with ThreadPoolExecutor(6) as ex: R = dict(ex.map(fin, [k for k in F if k in B]))
ch = [k for k, v in R.items() if v.pop("_c")]
for k, gs in json.load(open(D / "photo_extra_ok.json")).items():      # chosen by eye from the building's own site (2026-12-16)
    R[k] = dict(R.get(k) or {"candidates": len(gs)}, gallery=gs, cover=gs[0]["src"]); ch.append(k)
(D / "out/photos.json").write_text(json.dumps(R, indent=1, sort_keys=True)); json.dump(ch, open(D / "cache/photo_changed.json", "w"))
n = [len(v["gallery"]) for v in R.values()]; print("changed", len(ch), "| 3+:", sum(x >= 3 for x in n), "1-2:", sum(0 < x < 3 for x in n), "0:", len(B) - sum(x > 0 for x in n))
