"""Is each SightMap feed really this building's? python3 feed_name_audit.py <slug> [...]
Reads the community name inside the feed and compares it with our name, aliases and site address. FIU's Windsor Ludlam Trail was pinned to an Ohio
building's feed (2026-12-16). Output: names that share no word; a rename is possible, so look before changing. Writes data/<slug>/feed_name_audit.json."""
import json, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from common import campus
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
STOP = set("the at of on in by and apartments apartment homes residences living flats lofts place park phase i ii student housing luxury townhomes".split())
words = lambda s: {w for w in re.findall(r"[a-z0-9]+", (s or "").lower()) if w not in STOP}


def asset(u):
    for _ in range(2):
        r = subprocess.run(["curl", "-sL", "--max-time", "25", "--compressed", "-A", UA, "-H", "Accept: application/json", "-H", "Referer: https://sightmap.com/", u], capture_output=True, text=True).stdout
        time.sleep(.3)
        try:
            d = json.loads(r); d = d.get("data", d); p = sorted(x.get("price") or 0 for x in d.get("units") or [])
            return (d.get("asset") or {}).get("name"), len(p), (p[0], p[-1]) if p else None
        except Exception:
            pass
    return None, 0, None


for slug in sys.argv[1:]:
    d = campus(slug)["dir"]; b = json.load(open(d / "out/buildings.json")); b = b if isinstance(b, list) else b["buildings"]; B = {x["objectID"]: x for x in b}
    J = [(p, u) for p in json.load(open(d / "listing_config.json"))["properties"] if p["objectID"] in B for u in sorted(set(re.findall(r"https://sightmap\.com/app/api/v1/\w+/sightmaps/\d+", json.dumps(p))))]
    with ThreadPoolExecutor(3) as ex:
        A = list(ex.map(lambda j: asset(j[1]), J))
    bad = []
    for (p, u), (n, c, r) in zip(J, A):
        x = B[p["objectID"]]; ours = [x["canonical_name"], p.get("property_name"), *(x.get("aliases") or [])]
        host = re.sub(r"[^a-z0-9]", "", str(x.get("website_url") or "").lower()); w = words(n)
        if n and not any(w & words(o) for o in ours) and not any(len(k) > 3 and k in host for k in w):
            bad.append({"objectID": p["objectID"], "building": x["canonical_name"], "address": x.get("address"), "feed_name": n, "units": c, "rents": r, "feed": u, "website": x.get("website_url")})
    (d / "feed_name_audit.json").write_text(json.dumps(bad, indent=1))
    print(f"{slug}: {len(J)} feeds, {sum(a[0] is None for a in A)} unreadable, {len(bad)} with another name")
    for x in bad: print("   ", x["building"], "|", x["address"], "| feed:", x["feed_name"], x["units"], x["rents"], "|", x["website"])
