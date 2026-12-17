"""Step 7b, no LLM: buildings with < 3 amenities get a second phrase pass over ALL their own pages: every unit page of the
building on the Granite site, every card of their address on the managers' AppFolio portals, the saved site pages."""
import json, re, subprocess, sys, time
from pathlib import Path
D = Path(__file__).parent; sys.path.insert(0, str(D.parent.parent / "aggregator"))
import enrich_amenities as AM
from webtext import to_text
PH = json.load(open(D / "amenity_phrases.json")); P = {p["objectID"]: p for p in json.load(open(D / "listing_config.json"))["properties"]}
B = [b["objectID"] for b in json.load(open(D / "out/buildings.json"))]; AF = json.load(open(D / "cache/af_listings.json")); G = json.load(open(D / "cache/granite_imgs.json"))[0]
for s in B:
    rd = D / "raw" / s; o = rd / "amenities.json"; a = json.load(open(o)) if o.exists() else {"slug": s, "amenities": {}, "n": 0, "pages_read": []}
    if a["n"] >= 3: continue
    p = P.get(s); pr = (p or {}).get("params", {}); T = []
    if p and p["backend"] == "sitemap_unit_pages":
        for u in [u for u in G if (pr.get("slug_match") and re.search(pr["slug_match"], u.rstrip("/").rsplit("/", 1)[-1], re.I)) or u in pr.get("urls", [])][:12]:
            h = subprocess.run(["curl", "-sL", "-m", "40", "-A", "Mozilla/5.0", u], capture_output=True).stdout.decode(errors="replace"); time.sleep(.2)
            t = " ".join(to_text(h, u, keep_links=False, limit=99999).split()); i = t.find("Back to Search"); j = t.find("Request Information", i); k = t.find("Submit Amenities"); l = t.find("Processing Information", k); T.append((u, (t[i:j] if 0 <= i < j else "") + (" " + t[k + 7:l] if 0 <= k < l else "")))
    if p and p["backend"] == "appfolio_units":
        for x in AF:
            if any(x["address"].lower().startswith(m.lower()) for m in pr.get("address_match", [])): T.append((p["url"], x["text"]))
    if s == "835-main":
        for u, h in json.load(open(D / "cache/bwparks/pages.json")).items():
            if "835-main" in u: t = " ".join(to_text(h, u, keep_links=False, limit=99999).split()); i = t.find("Basics"); T.append((u, t[i:t.find("Ask an Agent", i)]))
        rd.mkdir(exist_ok=True)
    for f in rd.glob("*.html") if rd.exists() else []:
        if f.stem != "fingerprint" and not (p and p["backend"] == "sitemap_unit_pages") and s not in ("yugo-west-lafayette-river-market",): T.append(((p or {}).get("url", ""), " ".join(to_text(f.read_text(errors="replace"), "http://x", keep_links=False, limit=60000).split())))
    n0 = a["n"]; f = a["amenities"]
    for u, t in T:
        for term, rx in PH.items():
            m = term not in f and re.search(r"(?<!no )(?<!not )\b(?:" + rx + ")", t, re.I)
            if m: f[term] = {"status": "present", "evidence": t[max(0, m.start() - 30):m.end() + 40][:140], "evidence_type": "stated", "source_url": u, "method": "phrase"}
    if len(f) > n0:
        a.update(n=len(f), features={L: sorted(x for x in f if AM.LAYER.get(x) == L) for L in ("apartment", "community", "premium")}); o.write_text(json.dumps(a, indent=1))
    print(s, n0, "->", len(f), len(T), [x for x in f][:6])
