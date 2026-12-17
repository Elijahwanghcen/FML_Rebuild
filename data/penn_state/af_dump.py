"""Dump every listing on the local managers' public AppFolio portals -> cache/af_listings.json
(first-party manager listings: address, title, rent, bed/bath, sqft, available). Stops a portal at any refusal."""
import html, json, re, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "aggregator"))
from common import http_get
A = "nevinsre continentalre fairmount nittany ktfg ethosresidential".split()
t = lambda x: html.unescape(re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", x or ""))).strip()
out = []
for a in A + sys.argv[1:]:
    try: h = http_get(f"https://{a}.appfolio.com/listings", timeout=40)
    except Exception as e: print(a, "ERR", str(e)[:120]); continue
    if not h or re.search(r"just a moment|attention required", h, re.I): print(a, "BLOCKED/empty"); continue
    n = 0
    for b in re.split(r'(?=<div class="listing-item result)', h)[1:]:
        g = lambda rx: t((re.search(rx, b, re.S) or [None, ""])[1])
        dl = dict((t(k), t(v)) for k, v in re.findall(r'detail-box__label[^>]*>(.*?)</dt>.*?detail-box__value[^>]*>(.*?)</dd>', b, re.S))
        out.append({"portal": a, "address": g(r'js-listing-address[^>]*>(.*?)</span'), "title": g(r'js-listing-title[^>]*>(.*?)</h2'), **dl, "text": t(b)[:700]}); n += 1
    print(a, n, "pagination" if re.search(r'rel="next"|class="pagination', h) else "")
    time.sleep(2)
Path(__file__).with_name("cache").joinpath("af_listings.json").write_text(json.dumps(out, indent=1)); print(len(out))
