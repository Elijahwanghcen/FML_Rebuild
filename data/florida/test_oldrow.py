import sys,json; sys.path.insert(0,'../../aggregator')
import listing_adapters as LA
from concurrent.futures import ThreadPoolExecutor
R=[b for b in json.load(open('roster_enrich.json')) if b['canonical_name'].startswith(('Old Row','Haven at','Estates at Old'))]
def t(b):
    o={}
    for be in ('entrata_pp','entrata_fp_cards'):
        try:
            r=LA.HX.EXTRACTORS[be](b['website'],{}); o[be]=(len(r),sum(1 for x in r if x.get('base_rent') not in('',None)),sum(1 for x in r if x.get('layout_image_url')),[(x['unit_or_floorplan_label'],x['beds'],x['base_rent']) for x in r[:2]])
        except Exception as e: o[be]=str(e)[:80]
        if isinstance(o[be],tuple) and o[be][1]: break
    return b['canonical_name'],o
with ThreadPoolExecutor(2) as ex: res=list(ex.map(t,R))
for n,o in res: print(n,o)
