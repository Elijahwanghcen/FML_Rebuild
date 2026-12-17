"""Contact sheets for data/penn_state/out/photos.json (eye check). python3 photo_sheets.py -> photo_check/sheet_NN.jpg + index.json
Each row = one building: [cover] then gallery 0..n, labelled. 28 buildings per sheet."""
import re as _re
_s=open('photos_run.py').read(); exec(_s[:_s.index("if '--count'")])   # cached copies and per-host spacing
import json, io, hashlib, os, concurrent.futures as cf, urllib.request
from PIL import Image, ImageDraw, ImageFont
D = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(D, "photo_check"); os.makedirs(OUT, exist_ok=True)
P = json.load(open(os.path.join(D, "out/photos.json")))
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36"
def thumb(url):
    p = os.path.join(OUT, "t_" + hashlib.sha1(url.encode()).hexdigest()[:16] + ".jpg")
    if not os.path.exists(p):
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30).read()
            im = Image.open(io.BytesIO(b)).convert("RGB"); im.thumbnail((300, 200)); im.save(p, quality=80)
        except Exception:
            return None
    return p
ids = [k for k, v in P.items() if v.get("gallery")]
urls = {u for k in ids for u in [g["src"] for g in P[k]["gallery"]]}
with cf.ThreadPoolExecutor(4) as ex: TH = dict(zip(urls, ex.map(thumb, urls)))
F = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 11); idx = {}; N = 28
for si in range(0, len(ids), N):
    grp = ids[si:si + N]; im = Image.new("RGB", (2 * 660, 14 * 102), "white"); d = ImageDraw.Draw(im)
    for r, k in enumerate(grp):
        x0, y = (r // 14) * 660, (r % 14) * 102; d.text((x0 + 3, y), f"{si + r} {k}", fill="red", font=F)
        for i, g in enumerate(P[k]["gallery"][:5]):
            t = TH.get(g["src"])
            if t: a = Image.open(t); a.thumbnail((126, 86)); im.paste(a, (x0 + i * 130, y + 14))
        idx[si + r] = k
    im.save(os.path.join(OUT, f"sheet_{si // N:02d}.jpg"), quality=78)
json.dump(idx, open(os.path.join(OUT, "index.json"), "w"), indent=1)
print(len(ids), "buildings", (len(ids) + N - 1) // N, "sheets; failed thumbs:", sum(1 for v in TH.values() if not v))
