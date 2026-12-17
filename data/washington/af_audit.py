"""Does every AppFolio unit page we took photos or amenities from belong to its building? Reads the address in the page itself. -> cache/af_page_addr.json"""
import json, re, sys, html, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator")); import listing_adapters as LA, listing_adapters_extra as X
P = json.loads((D / "out/photos.json").read_text()); det = json.loads((D / "cache/af_details.json").read_text()); C = {p["objectID"]: p for p in json.loads((D / "listing_config.json").read_text())["properties"]}
B = {b["objectID"]: b for b in json.loads((D / "out/buildings.json").read_text())}
f = D / "cache/af_page_addr.json"; A = json.loads(f.read_text()) if f.exists() else {}
use = {}
for k, v in P.items():
    for g in v["gallery"]:
        if "/listings/detail/" in g["source_page"]: use.setdefault(g["source_page"], set()).add(k)
for k, L in det.items():
    for u in L: use.setdefault(u, set()).add(k)
def rd(u):
    if u in A: return
    try: h = LA.HX.fetch(u)
    except Exception as e: A[u] = "ERR " + str(e)[:50]; return
    t = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)\b.*?</\1>", " ", h, flags=re.S))))
    m = re.search(r"(\d{2,5}[^|]{4,90}?, (?:WA|Wa) 98\d{3})", t); A[u] = m[1] if m else "?" + t[:100]; time.sleep(.4)
with ThreadPoolExecutor(3) as ex: list(ex.map(rd, use))
f.write_text(json.dumps(A, indent=0))
N = X._addr_norm
def ok(k, u):
    a = A[u]; p = C.get(k, {}).get("params") or {}; am = p.get("address_match") or (p.get("prefer") or {}).get("params", {}).get("address_match") or [B[k]["address"].split(",")[0]]
    z = N(a.split(",")[0]); return any(z.startswith(N(x)) or N(x) in z or N(x) in N(a) for x in am)
if __name__ == "__main__":
    bad = [(k, A[u], u, sum(g["source_page"] == u for g in P.get(k, {}).get("gallery", []))) for u, ks in use.items() for k in ks if k in B and not ok(k, u)]
    print("pages", len(use), "wrong or unclear", len(bad), "buildings", len({b[0] for b in bad}), "photos on wrong pages", sum(b[3] for b in bad))
    for b in sorted(bad): print(b[0], "|", b[1][:70], "|", b[3])
