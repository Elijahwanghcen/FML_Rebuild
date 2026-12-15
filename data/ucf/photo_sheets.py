"""Contact sheets for data/ucf/out/photos.json (eye check). python3 photo_sheets.py -> photo_check/sheet_NN.jpg + index.json
Each row = one building: [cover] then gallery 0..n, labelled. 4 buildings per sheet."""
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
with cf.ThreadPoolExecutor(8) as ex: TH = dict(zip(urls, ex.map(thumb, urls)))
F = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 16)
idx = {}
for si in range(0, len(ids), 4):
    grp = ids[si:si + 4]; im = Image.new("RGB", (5 * 305, len(grp) * 228), "white"); d = ImageDraw.Draw(im)
    for r, k in enumerate(grp):
        y = r * 228; d.text((4, y + 2), k, fill="black", font=F)
        for i, g in enumerate(P[k]["gallery"][:5]):
            x = i * 305; t = TH.get(g["src"])
            if t: im.paste(Image.open(t), (x, y + 22))
            d.rectangle([x, y + 22, x + 22, y + 42], fill="yellow"); d.text((x + 5, y + 23), str(i), fill="black", font=F)
        idx[k] = [g["src"] for g in P[k]["gallery"]]
    im.save(os.path.join(OUT, f"sheet_{si // 4:02d}.jpg"), quality=80)
json.dump(idx, open(os.path.join(OUT, "index.json"), "w"), indent=1)
print(len(ids), "buildings", (len(ids) + 3) // 4, "sheets; failed thumbs:", sum(1 for v in TH.values() if not v))
