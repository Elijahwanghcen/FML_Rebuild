"""Check double_check_results.json against the brief: python3 double_check_verify.py <slug> [...]   exit 1 if a "not found" is not earned.
A `not_found` or `manager_known_no_rent` needs steps 1, 2, 3 and 4, and at least 3 different searches (4 steps of evidence, not a claim)."""
import json, sys
from collections import Counter
from common import campus
bad_any = False
for slug in sys.argv[1:]:
    d = campus(slug)["dir"]
    todo = {x["objectID"]: x for x in json.load(open(d / "double_check.json"))}
    f = d / "double_check_results.json"
    res = {x["objectID"]: x for x in (json.load(open(f)) if f.exists() else [])}
    bad = []
    for i, x in res.items():
        if x.get("verdict") not in ("not_found", "manager_known_no_rent"):
            continue
        steps = {int(str(s)[0]) for s in x.get("steps_done") or [] if str(s)[:1].isdigit()}
        n = len({str(s).strip().lower() for s in x.get("searches") or []})
        site = (todo.get(i) or {}).get("website")
        miss = sorted({1, 2, 3, 4} - steps)
        if miss or n < (1 if site else 3):
            bad.append(f"{x['name']} (missing steps {miss}, {n} searches)")
    left = [t["name"] for i, t in todo.items() if i not in res or res[i].get("verdict") == "not_searched"]
    print(slug, "list", len(todo), "|", dict(Counter(x.get("verdict") for x in res.values())), "| not earned", len(bad), "| still to search", len(left))
    for b in bad[:40]:
        print("   ", b)
    bad_any |= bool(bad)
sys.exit(1 if bad_any else 0)
