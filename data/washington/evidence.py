"""All evidence per street key: manager pages + vacancy feeds (AppFolio pages, Duda collections)."""
import json, re
from collections import defaultdict
from base import D, key, fix
def feeds():
    F = defaultdict(list); RX = re.compile(r"(\d{3,5}\s+.+)")
    for p, L in json.load(open(D / "cache/appfolio_survey.json")).items():
        for a, *r in L:
            k = key(re.sub(r"^[^\d]*(?=\d{3,5}\s)", "", a or ""))
            if k: F[k].append([p, a] + r)
    for p, d in json.load(open(D / "cache/duda_survey.json")).items():
        pn = re.sub(r"https?://|\.appfolio.*", "", d["db"] or p)
        for a, *r in d["rows"]:
            k = key(re.sub(r"^[^\d]*(?=\d{3,5}\s)", "", a or ""))
            if k and not any(x[0] == pn and x[1] == a for x in F[k]): F[k].append([pn, a] + r)
    return F
AE = json.load(open(D / "cache/address_evidence.json"))
