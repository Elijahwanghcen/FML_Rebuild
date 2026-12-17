import json,sys,re
sys.path.insert(0,'../../aggregator')
import throttled_lib, listing_adapters as LA
from concurrent.futures import ThreadPoolExecutor
C={c['objectID']:c for c in json.load(open('listing_config.json'))['properties']}
def f(kv):
    k,c=kv; u=c.get('url')
    if not u: return k,c.get('backend'),'nourl',u
    try: LA.HX.fetch(u); return k,c.get('backend'),'ok',u
    except Exception as e: return k,c.get('backend'),str(e)[:40],u
with ThreadPoolExecutor(6) as ex: R=list(ex.map(f,C.items()))
json.dump(R,open('cache/chk403.json','w'))
import collections; print(len(R),collections.Counter(r[2] for r in R))
for r in R:
    if '403' in r[2] or '429' in r[2]: print(r[0],r[1],r[3])
