"""Wide photo pass: structured sources. python3 photo_wide_feeds.py ugroup|appfolio|mls  -> data/_orchestration/photo_wide/<source>.jsonl (same shape as the render step)"""
import json, re, sys, time, html, collections
from common import DATA, norm_addr
import listing_adapters as LA, listing_adapters_extra as X
W = DATA / "_orchestration/photo_wide"; T = [t for t in json.load(open(W / "targets.json"))]
mode = sys.argv[1]; out = []
rec = lambda t, imgs, pages, st="ok": out.append(dict(campus=t["campus"], id=t["id"], url=t["url"], pages=pages, imgs=imgs, status=st))
if mode == "ugroup":
    A = "https://admin.ugroupcu.com/wp-json/custom/v1/properties?slug="; I = "https://admin.ugroupcu.com/property_images/"
    for t in T:
        if t["skip"] or "ugroupcu.com" not in (t["url"] or ""): continue
        s = t["seo"] or [t["url"].rstrip("/").rsplit("/", 1)[1]]; s = [s] if isinstance(s, str) else s; im = []
        for k in s[:3]:
            try: d = json.loads(LA.HX.fetch(A + k))
            except Exception as e: rec(t, [], [], str(e)[:60]); break
            pg = "https://ugroupcu.com/property-details/" + k; txt = json.dumps(d)
            if "--keys" in sys.argv: print(json.dumps(d)[:3000]); sys.exit()
            def walk(x, key=""):
                if isinstance(x, dict):
                    for a, b in x.items(): walk(b, a)
                elif isinstance(x, list):
                    for b in x: walk(b, key)
                elif isinstance(x, str) and re.search(r"\.(jpe?g|png|webp)$", x, re.I): im.append((key, x, pg))
            walk(d); time.sleep(1)
        else: rec(t, [dict(src=x if x.startswith("http") else x, alt="", w=0, h=0, k=k, page=p) for k, x, p in im], ["https://ugroupcu.com/property-details/" + k for k in s])
elif mode == "appfolio":
    P = {}
    for t in T:
        for h in t["appfolio"]: P.setdefault(h, []).append(t)
    for h, L in P.items():
        base = f"https://{h}.appfolio.com"
        try: H = LA.HX.fetch(base + "/listings")
        except Exception as e:
            for t in L: rec(t, [], [], str(e)[:60])
            continue
        items = re.split(r'(?=<div[^>]+class="[^"]*listing-item\b)', H)[1:]; ads = []
        for it in items:
            m = re.search(r'href="(/listings/detail/[^"?]+)', it); a = re.search(r'js-listing-address[^>]*>([^<]+)', it)
            if m and a: ads.append((html.unescape(a[1]).strip(), base + m[1]))
        for t in L:
            key = X.addr_key(t["address"]); alts = {key} | {X.addr_key(a) for a in t["aliases"] if re.match(r"\d", a)}
            m = [(a, u) for a, u in ads if any(k and (X.addr_key(a) == k or X.addr_key(a).startswith(k + " ")) for k in alts)]; im = []
            for a, u in m[:3]:
                try: D = LA.HX.fetch(u)
                except Exception: continue
                for s in dict.fromkeys(re.findall(r'https://images\.cdn\.appfolio\.com/[^"\'\s)]+?/large\.(?:jpe?g|png|webp)', D)): im.append(dict(src=s, alt="", w=0, h=0, k="appfolio", page=u))
                time.sleep(2)
            rec(t, im, [u for _, u in m[:3]], "ok" if m else "no ad today")
        print(h, len(ads), "ads", len(L), "buildings", flush=True); time.sleep(2)
elif mode == "mls":
    d = json.load(open(DATA / "fiu/cache/platinum/area.json")); cfg = {p["objectID"]: p for p in json.load(open(DATA / "fiu/listing_config.json"))["properties"]}
    print(d["rows"][0])
    for t in T:
        if t["campus"] != "fiu" or t["type"] != "condo_community": continue
        want = {X.addr_key(a) for a in (cfg.get(t["id"]) or {}).get("params", {}).get("addresses", []) if X.addr_key(a)}; im = []
        for r in d["rows"]:
            k = X.addr_key(r["address"])
            if any(k == w or (k.startswith(w + " ") and k[len(w):].split()[0] not in X._STREET_TYPES) for w in want) and r.get("image"):
                im.append(dict(src=re.sub(r"\?d=.*$", "", r["image"]), alt="", w=0, h=0, k="mls", page=d["listing_url"].format(mls=r["orig_mls_number"], city=r["city"].replace(" ", "-"), slug=re.sub("[^A-Za-z0-9]+", "-", r["address"])), date=r.get("close_date")))
        rec(t, im, [])
open(W / f"{mode}.jsonl", "w").write("".join(json.dumps(r) + "\n" for r in out)); print(mode, len(out), "buildings", sum(bool(r["imgs"]) for r in out), "with images", sum(len(r["imgs"]) for r in out), "images")
