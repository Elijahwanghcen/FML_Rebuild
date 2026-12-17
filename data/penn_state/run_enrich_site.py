"""enrich_site for buildings with a site (or page) of their own. Left out: shared manager hosts read from cache/pages at their crawl-delay
(arpm 10 s, apartmentstore 600 s, rentpmi...), hosts behind a bot check (brickwork, toftrees.net) and primemanagement (robots.txt blocks ClaudeBot)."""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
os.environ["FML_STOP_AT_CHALLENGE"]="1"; os.environ["FML_ALLOW_HEADED"]="0"
D=Path(__file__).resolve().parent; sys.path.insert(0,str(D.parents[1]/"aggregator"))
import enrich_site as E
from common import campus
SKIP=("arpm.com","apartmentstore.com","rentpmistatecollege","brickwork","toftrees.net","primemanagement","continentalrealestate","fairmountpm","psuhouses","collegewest","westcollegerealty","rentwestside","trouthousing")
cfg=campus("penn_state"); R=json.load(open(D/"roster_enrich.json")); only=set(sys.argv[1:])
L=[b for b in R if (b.get("website") or "") and not any(s in b["website"] for s in SKIP) and (not only or E.slugify(b["canonical_name"]) in only)]
def one(b):
    try: m=E.crawl(cfg,b); print(m["slug"],m["status"],sorted(m["pages"]),m["platforms"],flush=True)
    except Exception as e: print("ERR",b["canonical_name"],str(e)[:150],flush=True)
print(len(L),flush=True)
with ThreadPoolExecutor(4) as ex: list(ex.map(one,L))
print("DONE")
