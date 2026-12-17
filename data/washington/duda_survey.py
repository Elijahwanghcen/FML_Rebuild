"""Managers on an AppFolio-hosted (Duda) website: read the site's own appfolio-listings collection (all pages)."""
import json, re, sys
from rrio_lib import D
sys.path.insert(0, str(D.parents[1] / "aggregator"))
import common
f = D / "cache/duda_survey.json"; out = json.loads(f.read_text()) if f.exists() else {}
for dom in sys.argv[1:]:
    try:
        h = common.http_get(f"https://{dom}/", D / "cache/mgr")
        m = re.search(r"SiteAlias['\"]?\s*[:=]\s*['\"]([a-z0-9]+)['\"]", h); a = m[1]; L = []
        for pg in range(20):
            d = json.loads(common.http_get(f"https://{dom}/rts/collections/public/{a}/runtime/collection/appfolio-listings/query-data?pageSize=100&pageNumber={pg}"))
            v = [x.get("data", x) for x in d.get("values", [])]; L += v
            if len(v) < 100: break
        out[dom] = {"alias": a, "db": L[0].get("database_url") if L else None, "rows": [[x.get("full_address"), x.get("market_rent"), x.get("bedrooms"), x.get("bathrooms"), x.get("square_feet"), x.get("available_date"), x.get("marketing_title"), x.get("available")] for x in L]}
        print(dom, a, out[dom]["db"], len(L), sum("98105" in (x.get("full_address") or "") for x in L))
    except Exception as e: print(dom, "ERR", str(e)[:100])
f.write_text(json.dumps(out, indent=0))
