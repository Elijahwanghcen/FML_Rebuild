"""trybk.py 'name|backend|url|{json params}' ...  one live read per line, printed"""
import sys, json; sys.path.insert(0, "../../aggregator")
import listing_adapters as LA, listing_adapters_extra as X
for l in (sys.argv[1:] or sys.stdin.read().splitlines()):
    if not l.strip(): continue
    n, b, u, *p = l.split("|", 3); p = json.loads(p[0]) if p else {}
    et = p.pop("_x", "http")
    try: r = LA._run({"backend": b, "url": u, "params": p, "extractor_type": et}) or []; r = r[0] if isinstance(r, tuple) else r
    except Exception as e: print("ERR", n, b, str(e)[:160], flush=True); continue
    print("==", n, b, len(r)); [print("   ", x["unit_or_floorplan_label"][:46], "b", x["beds"], "ba", x["baths"], "sf", x["sqft"], "$", x["base_rent"], x.get("base_rent_high") or "", "|", (x["availability"] or "")[:80], "|img" if x.get("floorplan_image_url") else "") for x in r[:7]]
