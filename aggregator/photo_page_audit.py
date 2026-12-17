"""Do photos taken from a manager's unit ad belong to the building they are on? python3 photo_page_audit.py <slug> [...]
Opens each AppFolio ad page named as `source_page` in out/photos.json, reads the address printed on it and compares it with the building
(address, aliases, pin address_match). A neighbour's ad on the same list page was used at Washington (2026-12-16). Writes photo_page_audit.json."""
import html, json, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from common import campus
import listing_adapters as LA
import listing_adapters_extra as X
N = X._addr_norm


def read(u):
    for k in range(2):
        try:
            h = LA.HX.fetch(u)
            t = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)\b.*?</\1>", " ", h, flags=re.S))))
            m = re.search(r"(\d{1,5}[^|]{3,90}?, [A-Z][A-Za-z]\.? \d{5})", t)
            time.sleep(.3)
            return m[1] if m else "?" + t[:80]
        except Exception as e:
            err = "ERR " + str(e)[:50]; time.sleep(2)
    return err


for slug in sys.argv[1:]:
    d = campus(slug)["dir"]
    load = lambda f: json.load(open(d / f))
    b = load("out/buildings.json"); b = b if isinstance(b, list) else b["buildings"]; B = {x["objectID"]: x for x in b}
    P = load("out/photos.json"); C = {p["objectID"]: p for p in load("listing_config.json")["properties"]}
    use = {}
    for k, v in (P.items() if isinstance(P, dict) else ((x["objectID"], x) for x in P)):
        for g in (v.get("gallery") or []) + ([v["hero"]] if isinstance(v.get("hero"), dict) else []):
            sp = str(g.get("source_page") or "")
            if k in B and "appfolio.com/listings/detail/" in sp:
                use.setdefault((k, sp), []).append(g.get("src"))
    pages = sorted({u for _, u in use}); A = {}
    with ThreadPoolExecutor(3) as ex:
        A = dict(zip(pages, ex.map(read, pages)))
    bad, gone = [], 0
    for (k, u), srcs in sorted(use.items()):
        a = A[u]
        if a.startswith(("ERR", "?")):
            gone += 1; continue
        p = C.get(k, {}).get("params") or {}
        am = list(p.get("address_match") or []) + list(((p.get("prefer") or {}).get("params") or {}).get("address_match") or []) + [str(B[k].get("address") or "").split(",")[0]]
        am += [x for x in B[k].get("aliases") or [] if re.match(r"\d", x)]
        z = N(a)
        if not any(N(x) and N(x) in z for x in am):
            bad.append({"objectID": k, "building": B[k]["canonical_name"], "our_address": B[k].get("address"), "page_address": a, "page": u, "photos": srcs})
    (d / "photo_page_audit.json").write_text(json.dumps(bad, indent=1))
    print(f"{slug}: {len(pages)} ad pages on {len({k for k, _ in use})} buildings | gone or unreadable {gone} | address differs {len(bad)} ({sum(len(x['photos']) for x in bad)} photos, {len({x['objectID'] for x in bad})} buildings)")
    for x in bad[:14]:
        print("   ", x["building"][:34], "|", str(x["our_address"])[:34], "| ad:", x["page_address"][:60], "|", len(x["photos"]))
