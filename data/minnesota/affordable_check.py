"""Income / age / student restrictions printed on a named building's OWN site (home + faq/about/eligibility pages)."""
import json, re, sys
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator"))
import common
from webtext import fetch_html, links, to_text
from concurrent.futures import ThreadPoolExecutor
RX = re.compile(r"[^.|\n]{0,80}(?:income[- ](?:limit|restrict|qualif|requirement)|tax credit|section 42|section 8\b|full-time students? (?:are|is) not|student status|affordable housing|62\+|55\+|senior (?:living|apart|communit)|AMI\b|area median|public housing|condominium association|homeowners)[^.|\n]{0,90}", re.I)
def one(b):
    u = b["website"].split("?")[0]; h = fetch_html(u, D / "cache/peek") or ""; out = []
    for p in dict.fromkeys([u] + [x for x, t in links(h, u) if re.search(r"faq|about|eligib|income|qualif|afford", x, re.I)][:3]):
        for m in RX.finditer(to_text(fetch_html(p, D / "cache/peek") or "", p, keep_links=False)): out.append(m[0].strip()[:150])
    return b["canonical_name"], b["address"], list(dict.fromkeys(out))[:3]
if __name__ == "__main__":
    R = [b for b in json.load(open(D / "roster_merged.json")) if b.get("website") and b["dist_campus_m"] < 4100 and not common.is_ils(b["website"])
         and not re.search(r"housing.umn|aeon|mpha|millenn|gogopher|elmwood|dinkytownrentals|sua.umn", b["website"])]
    with ThreadPoolExecutor(4) as ex: res = list(ex.map(one, R))
    for n, a, o in res:
        if o: print(f"{n[:38]} | {(a or '')[:26]} | " + " // ".join(o))
