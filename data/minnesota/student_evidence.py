"""For named buildings outside the student neighbourhoods: does the building's OWN site talk to U of M students? (home + neighbourhood/location/FAQ pages)"""
import json, re, sys
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator"))
import common
from webtext import fetch_html, links, to_text
from concurrent.futures import ThreadPoolExecutor
RX = re.compile(r"[^.|\n]{0,90}(?:University of Minnesota|U of M\b|UMN\b|\bthe U\b|Dinkytown|student)[^.|\n]{0,90}")
CORE = {"Dinkytown", "Stadium Village", "Marcy-Holmes", "Southeast Como", "Prospect Park", "Cedar-Riverside"}
def one(b):
    u = b["website"].split("?")[0]; out = []
    h = fetch_html(u, D / "cache/peek") or ""
    pages = [u] + [x for x, t in links(h, u) if re.search(r"neighbo|location|area|student|faq|about", x, re.I)][:4]
    for p in dict.fromkeys(pages):
        t = to_text(fetch_html(p, D / "cache/peek") or "", p, keep_links=False)
        for m in RX.finditer(t): out.append([p, m[0].strip()])
    return b["canonical_name"], b["address"], len(h), [list(x) for x in dict.fromkeys(map(tuple, out))][:6]
if __name__ == "__main__":
    R = [b for b in json.load(open(D / "roster_merged.json")) if b.get("website") and b["dist_campus_m"] < 4300 and (b["neighborhood"] not in CORE or b["dist_campus_m"] > 1500)
         and not common.is_ils(b["website"]) and "housing.umn" not in b["website"] and not re.search(r"aeon|mpha|millenn|gogopher", b["website"])]
    with ThreadPoolExecutor(4) as ex: res = list(ex.map(one, R))
    (D / "cache/student_evidence.json").write_text(json.dumps(res, indent=0)); print(len(res))
    for n, a, l, o in res: print(f"{n[:40]} | {(a or '')[:34]} | {l} | {len(o)} | " + " // ".join(x[1][:110] for x in o[:2]))
