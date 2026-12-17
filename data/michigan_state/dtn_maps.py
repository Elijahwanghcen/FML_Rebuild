"""DTN building sites with an /availability page: the SightMap each one embeds (Wix page -> filesusr widget -> sightmap embed) -> cache/dtn_maps.json"""
import guard; guard.install()
import subprocess, json, re, glob, time, sys; from pathlib import Path; sys.path.insert(0, "../../aggregator")
from enrich_site import slugify; from urllib.parse import urlparse; import common
R = json.load(open("roster_enrich.json")); F = Path("cache/dtn_maps.json"); out = json.loads(F.read_text()) if F.exists() else {}
for b in R:
    s = slugify(b["canonical_name"]); h = "".join(open(x, errors="ignore").read() for x in glob.glob(f"raw/{s}/*.html"))
    if "securecafe.com/onlineleasing" not in h or (out.get(s) or {}).get("embed"): continue
    m = re.search(r'https?://[\w.-]+/(?:availability|interactive-map|property-map|sitemap-map)(?=["\\?])', h)
    if not m: out[s] = {}; continue
    o = Path(f"cache/rend/{s}_avail.html")
    if not o.exists(): subprocess.run(["node", "../../aggregator/render_clean.js", m.group(0), str(o.resolve())], capture_output=True, text=True, timeout=120); time.sleep(1.5)
    t = o.read_text() if o.exists() else ""
    e = re.search(r"sightmap\.com/embed/(\w+)", t)
    for w in re.findall(r'https://[\w-]+\.filesusr\.com/html/\w+\.html', t) if not e else []:
        try: e = re.search(r"sightmap\.com/embed/(\w+)", common.http_get(w, timeout=30))
        except Exception as x: print(s, str(x)[:80])
        if e: break
    out[s] = {"page": m.group(0), "embed": e and e.group(1)}; print(s, out[s], flush=True); F.write_text(json.dumps(out, indent=1))
F.write_text(json.dumps(out, indent=1)); print("DONE", len(out), sum(bool(v.get("embed")) for v in out.values()))
