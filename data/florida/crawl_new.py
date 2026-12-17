import json,sys,os; sys.path.insert(0,'../../aggregator')
import throttled_lib, enrich_site as E
from common import campus
cfg=campus('florida')
for b in json.load(open('roster_enrich.json')):
    if b['canonical_name'] in sys.argv[1:]:
        try: m=E.crawl(cfg,b); print(m['slug'],m['status'],sorted(m['pages']),m['platforms'],flush=True)
        except Exception as e: print('ERR',b['canonical_name'],str(e)[:120],flush=True)
