"""Wide photo pass, step 4: contact sheets for the look by eye.  python3 photo_wide_sheets.py <tag> <source,source> [buildings per sheet=14]
One row per building: number, name, then its new images 0..13. Index in sheets/<tag>.json."""
import json, sys
from PIL import Image, ImageDraw, ImageFont
from common import DATA
W = DATA / "_orchestration/photo_wide"; (W / "sheets").mkdir(exist_ok=True); tag, src = sys.argv[1], set(sys.argv[2].split(",")); N = int(sys.argv[3]) if len(sys.argv) > 3 else 14
P = json.load(open(W / "picked.json")); seen = set()
for f in (W / "sheets").glob("*.json"):
    if f.stem != tag: seen |= {x["k"] for x in json.load(open(f))}
K = [k for k in P if k not in seen and any(g["source"] in src for g in P[k]["new"])]
F = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 15); idx = []
for s in range(0, len(K), N):
    o = Image.new("RGB", (14 * 140, N * 124), "white"); d = ImageDraw.Draw(o)
    for r, k in enumerate(K[s:s + N]):
        v = P[k]; d.text((4, r * 124), f"{s + r}: {v['name']} | {v['address'][:38]} | {k.split('/')[0]} | has {v['have']}", fill="black", font=F)
        for c, g in enumerate(v["new"][:14]):
            im = Image.open(g["th"]); im.thumbnail((137, 104)); o.paste(im, (c * 140, r * 124 + 18)); d.rectangle([c * 140, r * 124 + 18, c * 140 + 18, r * 124 + 34], fill="yellow"); d.text((c * 140 + 2, r * 124 + 18), str(c), fill="red", font=F)
        idx.append({"n": s + r, "k": k, "srcs": [g["src"] for g in v["new"][:14]]})
    o.save(W / f"sheets/{tag}_{s // N:02d}.jpg", quality=84)
json.dump(idx, open(W / f"sheets/{tag}.json", "w")); print(tag, len(K), "buildings", (len(K) + N - 1) // N, "sheets", sum(len(i["srcs"]) for i in idx), "images")
