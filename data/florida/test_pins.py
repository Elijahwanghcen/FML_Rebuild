import sys,json; sys.path.insert(0,'../../aggregator')
import throttled_lib
import listing_adapters as LA
from concurrent.futures import ThreadPoolExecutor
def t(p):
    try: r=LA._run({'backend':p['backend'],'url':p['url'],'params':p.get('params') or {}}); r=r[0] if isinstance(r,tuple) else r
    except Exception as e: return p,None,repr(e)[:90]
    return p,r,''
P=json.load(open(sys.argv[1])); good=[]
with ThreadPoolExecutor(2) as ex:
    for p,r,e in ex.map(t,P):
        q=[x for x in r or [] if x.get('base_rent') not in('',None)]
        print(p['name'][:28],'|',p['backend'],'|',len(r or []),len(q),e,[(str(x['unit_or_floorplan_label'])[:22],x['beds'],x['baths'],x['sqft'],x['base_rent']) for x in (r or [])[:5]],flush=True)
        if q or p.get('keep'): good.append(p)
json.dump(good,open(sys.argv[1].replace('cand_','pins_'),'w'),indent=1)
