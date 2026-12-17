"""Read every page of each manager's public AppFolio listings. -> cache/appfolio_survey.json {portal: [[address,rent,bed/bath,available,title],...]}"""
import json, sys
from rrio_lib import D
sys.path.insert(0, str(D.parents[1] / "aggregator"))
import listing_adapters, listing_adapters_extra as X, lxml.html
f = D / "cache/appfolio_survey.json"; out = json.loads(f.read_text()) if f.exists() else {}
for p in sys.argv[1:]:
    L, seen = [], set()
    try:
        for pg in range(1, 6):
            r = lxml.html.fromstring(X.HX.fetch(f"https://{p}.appfolio.com/listings" + (f"?page={pg}" if pg > 1 else ""))); n = 0
            for c in r.xpath(f"//div[{X._cls('listing-item')}]"):
                i = c.get("id") or lxml.html.tostring(c)[:400]
                if i in seen: continue
                seen.add(i); n += 1
                a = X._t(X._first(c, f".//*[{X._cls('js-listing-address')}]"))
                d = {X._t(X._first(q, ".//dt")).lower(): X._t(X._first(q, ".//dd")) for q in c.xpath(f".//div[{X._cls('detail-box__item')}]")}
                L.append([a, d.get("rent"), d.get("bed / bath"), d.get("available"), X._t(X._first(c, f".//*[{X._cls('js-listing-title')}]"))])
            if n < 100: break
        out[p] = L; print(p, len(L), len([1 for x in L if x[0] and ("98105" in x[0] or "98115" in x[0])]), flush=True)
    except Exception as e: print(p, "ERR", str(e)[:80])
f.write_text(json.dumps(out, indent=0))
