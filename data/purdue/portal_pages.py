"""Buildings listed only on a manager's AppFolio portal: put the building's OWN listing detail pages (text + full-size photos) in
raw/<id>/. A shared page (portal index, 'other properties') would give every building the same amenities and photos, so it is
removed. Run after enrich_site, before enrich_amenities."""
import html, json, re, subprocess, sys, time
from collections import Counter
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator"))
import listing_adapters as LA, listing_adapters_extra as X
cache = D / "cache/af_detail"; cache.mkdir(exist_ok=True)
def get(u):
    f = cache / (re.sub(r"\W+", "_", u.split("://")[1])[-120:] + ".html")
    if not f.exists(): subprocess.run(["curl", "-sL", "-m", "45", u, "-o", str(f)]); time.sleep(.3)
    return f.read_text(errors="replace") if f.exists() else ""
R = {b["canonical_name"]: b for b in json.load(open(D / "roster_enrich.json"))}
norm = lambda u: (u or "").split("?")[0].rstrip("/").lower()
share = Counter(norm(b.get("website")) for b in R.values())
idx, n = {}, Counter()
for p in json.load(open(D / "manager_pins.json")):
    if p["backend"] != "appfolio_units": continue
    po = p["url"]; b = R[p["property_name"]]; rd = D / "raw" / p["objectID"]; rd.mkdir(exist_ok=True)
    if po not in idx: idx[po] = re.split(r'(?=<div class="listing-item result)', get(po))[1:]
    det = []
    for c in idx[po]:
        m = re.search(r'js-listing-address[^>]*>(.*?)</span', c, re.S); u = re.search(r"/listings/detail/[a-f0-9-]+", c)
        if m and u and X._addr_matches(" ".join(html.unescape(re.sub("<[^>]+>", " ", m.group(1))).split()), p["params"]["address_match"]): det.append(po.rsplit("/", 1)[0] + u.group(0))
    body, imgs = [], []
    for u in list(dict.fromkeys(det))[:6]:
        h = get(u); h2 = re.sub(r"<(script|style|noscript|iframe)\b.*?</\1>", " ", h, flags=re.S | re.I)
        i = h2.find("<body"); body.append(h2[i if i > 0 else 0:])
        imgs += re.findall(r"https://images\.cdn\.appfolio\.com/[^\"')\s]+/large\.(?:jpe?g|png|webp)", h, re.I)
    mp = rd / "meta.json"; meta = json.loads(mp.read_text()) if mp.exists() else {"slug": p["objectID"], "pages": {}, "platforms": [], "status": "no_website"}
    if share[norm(b.get("website"))] > 1 or "appfolio.com" in (b.get("website") or ""):
        for k in list(meta["pages"]):
            if k != "portal": (rd / f"{k}.html").unlink(missing_ok=True); meta["pages"].pop(k)
        meta["shared_page_dropped"] = True
    if body:
        (rd / "gallery9.html").write_text("<html><body>" + "\n".join(body) + "".join(f'<img src="{x}">' for x in dict.fromkeys(imgs)) + "</body></html>")
        meta["pages"]["gallery9"] = det[0]; meta["platforms"] = sorted(set(meta["platforms"]) | {"appfolio"})
    meta["status"] = "ok" if meta["pages"] else "no_website"; mp.write_text(json.dumps(meta, indent=1))
    n["with listings" if body else "none listed"] += 1; n["shared page dropped"] += bool(meta.get("shared_page_dropped"))
print(dict(n))
