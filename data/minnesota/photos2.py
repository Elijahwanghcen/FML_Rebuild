"""Round 2 photos: raw-page candidates (cap 14) + the AppFolio detail pages of units listed at the building; my eye-check drops (photo_drops.json),
other-address names, near-duplicates and cross-building repeats removed; 5 kept. Writes out/photos.json."""
import json, re, sys, io, time, html, hashlib, collections, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator")); sys.path.insert(0, str(D))
import building_photos as BP, listing_adapters as LA, pins
from urllib.parse import urljoin
from PIL import Image
drops = set(json.loads((D / "photo_drops.json").read_text())); B = {b["objectID"]: b for b in json.loads((D / "out/buildings.json").read_text())}
EXTRA = json.loads((D / "photo_extra.json").read_text()) if (D / "photo_extra.json").exists() else {}   # oid -> [page urls]
SHARED_OK = {"dinnaken-house"}; PORTFOLIO = {"brick-and-beam-flats", "bridgewater-crossing-apartments", "five-twenty-apartments", "925-4th-st-se", "9th-street-flats", "gopher-commons", "the-freund-haus", "515-5th-ave-se"}  # saved pages are the manager's portfolio
def num(a): m = re.match(r"(\d+)", a or ""); return m.group(1) if m else ""
def addrs(b): return {num(x) for x in [b.get("address")] + list(b.get("aliases") or []) + [b["canonical_name"]]} - {""}
# 1. AppFolio detail pages
P = {}
for q in pins.P:
    p = q["params"].get("prefer", {}).get("params") or q["params"]; u = q["params"].get("prefer", {}).get("url") or q["url"]
    if "appfolio.com/listings" in u and p.get("address_match"): P.setdefault(u, []).append((pins.slugify(q["name"]), p["address_match"]))
norm = lambda s: re.sub(r"[^a-z0-9 ]", "", s.lower().replace("southeast", "se").replace("avenue", "ave").replace("street", "st"))
det = collections.defaultdict(list)
for u, bl in P.items():
    try:
        h = LA.HX.fetch(u)
        for k in range(2, 6):   # AppFolio prints 300 cards a page
            if f"page={k}" not in h: break
            h += LA.HX.fetch(f"{u}?page={k}")
    except Exception as e: print("portal", u, str(e)[:50]); continue
    for m in re.finditer(r'href="(/listings/detail/[0-9a-f-]+)"', h):
        seg = norm(re.sub(r"<[^>]+>", " ", h[m.start():m.start() + 6000].split("js-listing-item")[0]))
        for oid, am in bl:
            if any(norm(a) in seg for a in am):
                l = urljoin(u, m.group(1))
                if l not in det[oid]: det[oid].append(l)
    time.sleep(1)
(D / "cache/af_details.json").write_text(json.dumps(det, indent=1)); print("buildings with AppFolio unit pages", len(det))
def imgs_of(page):
    try: h = LA.HX.fetch(page)
    except Exception:
        if page not in sum(EXTRA.values(), []): return []
        try: h = LA._rendered(page)
        except Exception: return []
    L = [html.unescape(x) for x in re.findall(r'https://images\.cdn\.appfolio\.com/[^"\'\s)]+?/large\.\w+(?:\?\d+)?', h)]
    if not L and h.count("<img") < 6 or "krcapartments" in page:
        try: h = LA._rendered(page)
        except Exception: pass
    if not L: L = [urljoin(page, html.unescape(s)) for s in re.findall(r'(?:src|href|data-src|data-image|content)="([^"]+\.(?:jpe?g|png|webp)[^"]*)"', h, re.I)]
    return list(dict.fromkeys(L))
def ahash(src):
    f = D / "photo_check" / ("h_" + hashlib.sha1(src.encode()).hexdigest()[:16] + ".jpg")
    if not f.exists():
        r = urllib.request.urlopen(urllib.request.Request(src, headers={"User-Agent": LA.HX.UA if hasattr(LA.HX, "UA") else "Mozilla/5.0"}), timeout=30).read()
        im = Image.open(io.BytesIO(r)).convert("RGB"); im.thumbnail((300, 200)); im.save(f, quality=80)
    g = Image.open(f).convert("L").resize((9, 8)); p = list(g.getdata()); return sum(1 << i for i in range(64) if p[i + i // 8] > p[i + i // 8 + 1])
def other_address(b, g):
    a = addrs(b); s = g["src"].split("?")[0].rsplit("/", 1)[-1]
    if "millenniummn.com/wp-content/uploads/201" in g["src"]: return num(s) not in a
    if "dinkytownrentals.com" in g["src"] and re.search(r"/rentals/", g["source_page"]): return not any(re.search(rf"(?<!\d){x}(?!\d)", s) for x in a)
    m = re.search(r" at (\d{2,4}) [A-Z0-9]", g["title"]); return bool(m and m.group(1) not in a)
def one(oid):
    b = B[oid]; rd = D / "raw" / oid; got = []
    if rd.is_dir() and oid not in PORTFOLIO: got = BP.pick(oid, b, rd, 22)[1]["gallery"]
    if oid not in SHARED_OK and len(det.get(oid, [])) and all(g["source_page"].rstrip("/").count("/") <= 3 for g in got): pass
    for page in EXTRA.get(oid, []) + det.get(oid, [])[:3]:
        if len(got) >= 14: break
        for s in imgs_of(page)[:40]:
            if len(got) >= 14: break
            if s in {g["src"] for g in got} or BP.is_ils(s): continue
            q = BP.PI.image_gate(s)
            if q.get("ok") and q["verdict"] == "photo_like" and q["w"] >= 500 and q["h"] >= 300 and 1 / 1.6 <= q["w"] / q["h"] <= 3.2:
                got.append({"src": s, "title": f"{b['canonical_name']} photo", "source_page": page, "w": q["w"], "h": q["h"]})
    out, hs = [], []
    for g in got:
        if g["src"] in drops or other_address(b, g): continue
        try: h = ahash(g["src"])
        except Exception: continue
        if any(bin(h ^ x).count("1") <= 5 for x in hs): continue
        hs.append(h); out.append(dict(g, _h=h))
    return oid, out
ids = sys.argv[1].split(",") if len(sys.argv) > 1 else list(B)
with ThreadPoolExecutor(6) as ex: R = dict(ex.map(one, ids))
cnt = collections.defaultdict(set)
for k, v in R.items():
    for g in v: cnt[g["_h"]].add(k)
old = json.loads((D / "out/photos.json").read_text()) if len(sys.argv) > 1 else {}
for k, v in R.items():
    v = [g for g in v if len(cnt[g["_h"]]) == 1 or k in SHARED_OK or "elmwood" in k or cnt[g["_h"]] <= {"800-4th-st-se", "806-4th-st-se", "812-4th-st-se"}][:9 if "--wide" in sys.argv else 5]
    for g in v: g.pop("_h")
    ext = [g for g in v if re.search(r"exterior|building|facade|outside|entrance", g["title"], re.I)]
    old[k] = {"cover": (ext or v or [{"src": None}])[0]["src"], "gallery": v, "check_by_eye": True}
(D / "out/photos.json").write_text(json.dumps(old, indent=1, sort_keys=True))
c = collections.Counter(min(len(v["gallery"]), 5) for v in old.values()); print(dict(c)); print("under 3:", " ".join(f"{k}:{len(v['gallery'])}" for k, v in sorted(old.items()) if len(v["gallery"]) < 3))
