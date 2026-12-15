"""Plan-image contact sheets from out/units_<date>.json: one row per building, up to 8 distinct layout images.
python3 plan_sheets.py out/units_2026-12-14.json -> plan_check/sheet_NN.jpg + index.json {objectID: [url,...]}"""
import json, io, hashlib, os, sys, collections, concurrent.futures as cf, urllib.request
from PIL import Image, ImageDraw, ImageFont
D = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(D, "plan_check"); os.makedirs(OUT, exist_ok=True)
U = json.load(open(os.path.join(D, sys.argv[1])))
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36"
by = collections.OrderedDict()
for u in U:
    s = u.get("layout_image_url")
    if s and s not in by.setdefault(u["property_objectID"], []): by[u["property_objectID"]].append(s)
by = {k: v[:8] for k, v in by.items() if v}
def thumb(url):
    p = os.path.join(OUT, "t_" + hashlib.sha1(url.encode()).hexdigest()[:16] + ".jpg")
    if not os.path.exists(p):
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30).read()
            im = Image.open(io.BytesIO(b)); im = im.convert("RGBA"); bg = Image.new("RGB", im.size, "white"); bg.paste(im, mask=im.split()[3])
            bg.thumbnail((180, 180)); bg.save(p, quality=80)
        except Exception:
            return None
    return p
urls = {u for v in by.values() for u in v}
with cf.ThreadPoolExecutor(8) as ex: TH = dict(zip(urls, ex.map(thumb, urls)))
F = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 15); ids = list(by)
for si in range(0, len(ids), 4):
    grp = ids[si:si + 4]; im = Image.new("RGB", (8 * 185, len(grp) * 205), "white"); d = ImageDraw.Draw(im)
    for r, k in enumerate(grp):
        y = r * 205; d.text((4, y + 2), k, fill="black", font=F)
        for i, s in enumerate(by[k]):
            x = i * 185; t = TH.get(s)
            if t: im.paste(Image.open(t), (x, y + 20))
            else: d.text((x + 5, y + 80), "FAILED", fill="red", font=F)
            d.rectangle([x, y + 20, x + 18, y + 38], fill="yellow"); d.text((x + 4, y + 21), str(i), fill="black", font=F)
    im.save(os.path.join(OUT, f"sheet_{si // 4:02d}.jpg"), quality=80)
json.dump(by, open(os.path.join(OUT, "index.json"), "w"), indent=1)
print(len(ids), "buildings", (len(ids) + 3) // 4, "sheets; failed:", sum(1 for v in TH.values() if not v))
