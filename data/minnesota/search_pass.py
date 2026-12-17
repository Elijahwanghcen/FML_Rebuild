"""Second/third pass search: Bing through the scrape Chrome, 6-9 s apart. Saves hits; then fetches non-ILS hits and greps for the address + a rent.
usage: search_pass.py <out.json> < queries (slug<TAB>query)"""
import sys, json, re, time, random, base64, html
from pathlib import Path
from urllib.parse import quote_plus, urlparse, parse_qs
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "aggregator"))
import listing_adapters as LA
from common import is_ils
out = Path(sys.argv[1]); res = json.loads(out.read_text()) if out.exists() else {}
def real(u):
    q = parse_qs(urlparse(u).query).get("u", [""])[0]
    if q.startswith("a1"):
        try: return base64.urlsafe_b64decode(q[2:] + "=" * (-len(q[2:]) % 4)).decode()
        except Exception: pass
    return u
for line in sys.stdin:
    s, q = line.rstrip("\n").split("\t"); k = s + " :: " + q
    if k in res: continue
    try: h = LA._rendered("https://www.bing.com/search?q=" + quote_plus(q))
    except Exception as e: print("ERR", s, str(e)[:60], flush=True); time.sleep(10); continue
    hits = []
    for b in re.findall(r'<li class="b_algo".*?</li>', h, re.S):
        m = re.search(r'<h2[^>]*>.*?href="([^"]+)"[^>]*>(.*?)</a>', b, re.S)
        if not m: continue
        t = lambda x: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()
        u = real(html.unescape(m.group(1))); p = re.search(r"<p[^>]*>(.*?)</p>", b, re.S)
        hits.append({"url": u, "title": t(m.group(2))[:120], "snip": t(p.group(1))[:260] if p else "", "ils": bool(is_ils(u))})
    res[k] = hits; out.write_text(json.dumps(res, indent=1)); print(s, len(hits), sum(not x["ils"] for x in hits), flush=True)
    time.sleep(random.uniform(5, 9))
