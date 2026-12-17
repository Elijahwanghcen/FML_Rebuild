"""Wide photo pass, step 3: raw candidates -> checked thumbs -> contact sheets.  python3 photo_wide_pick.py <source> [...]
Keeps per building up to 14 new images that are real photos by size, shape, border and colour; drops names of logos/plans/maps, images rejected by eye in earlier
passes, photos the building already has, near-copies (dHash), and images that show up for 3+ differently addressed buildings of the same source (site furniture)."""
import io, json, re, sys, hashlib, subprocess, collections, glob, time, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image
from common import DATA, UA, is_ils
import plan_images as PI
from building_photos import NOT_PLACE, caption
W = DATA / "_orchestration/photo_wide"; TH = W / "th"; TH.mkdir(exist_ok=True); MAX, TRY = 14, 34
T = {t["campus"] + "/" + t["id"]: t for t in json.load(open(W / "targets.json"))}
def norm(u):
    if not re.search(r"\.(aspx|php|ashx)|/_next/image|[?&](p|url|src|image|id|fileName)=", u): u = u.split("?")[0]
    u = re.sub(r"/v1/(fill|crop|fit)/.*", "", u); u = re.sub(r"(-\d+x\d+|-\d+w|-scaled)(?=\.\w+$)", "", u)
    return re.sub(r"^https?://(www\.)?", "", re.sub(r"/(?:[a-z]{1,2}_[a-z0-9.:]+)(?:,[^/]*)?(?=/)", "", u)).lower()
rej = set()
for f in glob.glob(str(DATA / "*/photo*reject*.json")) + glob.glob(str(DATA / "*/photo*drop*.json")) + glob.glob(str(DATA / "*/photos_removed.json")):
    rej |= {norm(u) for u in re.findall(r'https?://[^"\s]+', open(f).read())}
BADN = re.compile(r"logo|icon|sprite|badge|placeholder|coming[-_ ]?soon|equal[-_ ]?housing|avatar|qr[-_]?code|adobestock|shutterstock|istock|gettyimages|stock[-_]photo|unsplash|pexels|flag|seal|map|pet[-_s]|\bdog|\bcat[-_s.]|headshot|testimonial|widget|banner[-_]?ad|thumbnail_video|youtube|ytimg|gravatar|tile\.openstreet|maps\.g|doubleclick|facebook|pixel", re.I)
hl = collections.defaultdict(lambda: threading.Semaphore(3))
def full(u):
    """the full-size file behind a shrunken WordPress / Jetpack / Squarespace link"""
    if re.search(r"/wp-content/|i\d\.wp\.com", u) and re.search(r"[?&](fit|resize|w|h)=", u): u = u.split("?")[0]
    return u
def fetch(u):
    with hl[urlsplit(u).netloc]:
        cp = subprocess.run(["curl", "-sL", "--max-time", "30", "--max-filesize", "40000000", "-A", UA, "-H", "Accept: image/avif,image/webp,image/*,*/*", "-w", "\n%{http_code} %{url_effective}", u], capture_output=True)
        b, _, tail = cp.stdout.rpartition(b"\n"); code, _, fin = tail.decode(errors="replace").partition(" "); return code, b, fin
def look(u):
    f = TH / (hashlib.sha1(norm(u).encode()).hexdigest()[:16] + ".json")
    if f.exists(): return json.loads(f.read_text())
    o = {"src": u, "ok": False}
    try:
        code, b, fin = fetch(u); o["code"] = code
        if code == "200":
            im = Image.open(io.BytesIO(b)); im.load(); w, h = im.size; o.update(w=w, h=h); im = im.convert("RGBA"); bg = Image.new("RGBA", im.size, "white"); bg.alpha_composite(im); im = bg.convert("RGB")
            s = im.resize((48, 36)); px = list(s.get_flattened_data()); flat = sum(min(p) > 235 or max(p) < 18 for p in px) / len(px); q = collections.Counter((p[0] // 24, p[1] // 24, p[2] // 24) for p in px)
            edge = [p for i, p in enumerate(px) if i < 48 or i >= len(px) - 48 or i % 48 in (0, 47)]; eb = collections.Counter((p[0] // 24, p[1] // 24, p[2] // 24) for p in edge).most_common(1)[0][1] / len(edge)
            g = im.convert("L").resize((9, 8)); p = list(g.get_flattened_data()); dh = sum((p[r * 9 + c] > p[r * 9 + c + 1]) << (r * 8 + c) for r in range(8) for c in range(8))
            o.update(flat=round(flat, 2), border=round(eb, 2), colors=len(q), dh=f"{dh:016x}")
            o["ok"] = w >= 400 and h >= 260 and 1 / 1.8 <= w / h <= 3.2 and flat < .5 and eb < .55 and len(q) >= 25
            if o["ok"]: im.thumbnail((300, 225)); im.save(str(f)[:-5] + ".jpg", quality=80); o["th"] = str(f)[:-5] + ".jpg"
    except Exception as e: o["err"] = str(e)[:60]
    f.write_text(json.dumps(o)); return o
def main(srcs):
    recs = []
    for s in srcs: recs += [dict(json.loads(l), source=s) for l in open(W / f"{s}.jsonl")]
    use = collections.defaultdict(set)
    for r in recs:
        for i in r["imgs"]: use[norm(i["src"])].add(T[r["campus"] + "/" + r["id"]]["address"].split(",")[0])
    def job(r):
        k = r["campus"] + "/" + r["id"]; t = T[k]; have = {norm(u) for u in t["have"]}; c, seen = [], set(have)
        for i in r["imgs"]:
            i["src"] = full(i["src"]); n = norm(i["src"]); nm = i["src"].split("?")[0].rsplit("/", 1)[-1] + " " + i["alt"]
            if n in seen or n in rej or is_ils(i["src"]) or "x" in i["k"][-1:] or i["src"].split("?")[0].lower().endswith((".svg", ".gif")): continue
            if r["source"] != "mls" and (BADN.search(nm) or BADN.search(i["src"].split("?")[0]) and not re.search("map", i["src"]) or NOT_PLACE.search(nm) or (PI.STRONG.search(nm) and not PI.PHOTO.search(nm))): continue
            if i["w"] > 40 and i["h"] > 40 and (i["w"] < 200 or i["h"] < 130) and i["k"] == "img" and not re.search(r"thumb|[-_]\d+x\d+|w_\d+|resize|small", i["src"]): continue
            if len(use[n]) >= 3: continue
            seen.add(n); c.append(i)
        pri = lambda i: (0 if re.search(r"exterior|building|front|facade|aerial|entrance|outside|street|sign", i["src"] + i["alt"], re.I) else 1, {"img": 0, "lazy": 0, "link": 0, "appfolio": 0, "mls": 0, "bg": 1, "data": 1, "js": 2}.get(i["k"], 1))
        c.sort(key=pri) if r["source"] != "mls" else None
        hs = [int(look(u)["dh"], 16) for u in t["have"] if look(u).get("dh")] if t["have"] else []; got = []; tried = 0
        for i in c[:TRY]:
            if len(got) >= MAX: break
            o = look(i["src"]); tried += 1
            if not o.get("ok"): continue
            d = int(o["dh"], 16)
            if any(bin(d ^ x).count("1") <= 6 for x in hs): continue
            hs.append(d); got.append({"src": i["src"], "alt": i["alt"], "title": caption(i["alt"], i["src"], t["name"]), "page": i["page"], "w": o["w"], "h": o["h"], "th": o["th"], "k": i["k"], "source": r["source"]})
        return k, {"name": t["name"], "address": t["address"], "have": len(t["have"]), "status": r["status"], "raw": len(r["imgs"]), "cands": len(c), "new": got, "title": r.get("title")}
    f = W / "picked.json"; out = json.load(open(f)) if f.exists() else {}
    with ThreadPoolExecutor(14) as ex:
        for k, v in ex.map(job, recs):
            if k in out:
                old = [g for g in out[k]["new"] if g["source"] not in srcs]; v["new"] = old + [g for g in v["new"] if g["src"] not in {o["src"] for o in old}]
            out[k] = v
    json.dump(out, open(f, "w"), indent=1)
    X = [out[r["campus"] + "/" + r["id"]] for r in recs]; print(srcs, len(X), "buildings | reach 5+:", sum(x["have"] + len(x["new"]) >= 5 for x in X), "| some new", sum(bool(x["new"]) for x in X), "| images", sum(len(x["new"]) for x in X), "| status", collections.Counter(x["status"][:30] for x in X).most_common(8))
if __name__ == "__main__": main(sys.argv[1:])
