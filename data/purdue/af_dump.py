"""Dump every Greater Lafayette listing on the local managers' public AppFolio portals -> cache/af_listings.json
(first-party manager listings: address, title, rent, bed/bath, sqft, available)."""
import html, json, re, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "aggregator"))
from common import http_get
A = "granitesl evergreenrentals bkmgmt weidamgmt muinzer sorola accuratepm titanmanagementgroup mgmtadvantage coreredevelopment".split()
t = lambda x: html.unescape(re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", x or ""))).strip()
out = []
for a in A + sys.argv[1:]:
    h = http_get(f"https://{a}.appfolio.com/listings", timeout=40)
    for b in re.split(r'(?=<div class="listing-item result)', h)[1:]:
        g = lambda rx: t((re.search(rx, b, re.S) or [None, ""])[1])
        ad = g(r'js-listing-address[^>]*>(.*?)</span')
        if "afayette" not in ad: continue
        dl = dict((t(k), t(v)) for k, v in re.findall(r'detail-box__label[^>]*>(.*?)</dt>.*?detail-box__value[^>]*>(.*?)</dd>', b, re.S))
        out.append({"portal": a, "address": ad, "title": g(r'js-listing-title[^>]*>(.*?)</h2'), **dl, "text": t(b)[:700]})
    time.sleep(1)
Path(__file__).with_name("cache").joinpath("af_listings.json").write_text(json.dumps(out, indent=1)); print(len(out))
