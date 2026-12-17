import sys,re,json
sys.path.insert(0,'../../aggregator')
import throttled_lib, listing_adapters as LA
from webtext import to_text
from concurrent.futures import ThreadPoolExecutor
B={b['objectID']:b for b in json.load(open('out/buildings.json'))}; U=json.load(open('out/units_2026-12-15.json')); U=U if isinstance(U,list) else U['units']
by={}
for r in U:
    if r.get('price_min') and 'swamprentals' not in str(r.get('source_url')) and 'gatorrentals' not in str(r.get('source_url')): by.setdefault(r['property_objectID'],[]).append((r.get('beds'),r['price_min'],r.get('rent_basis')))
def f(i):
    n=B[i].get('name') or B[i].get('canonical_name'); s=re.sub(r'[^a-z0-9]+','-',n.lower()).strip('-'); c=re.sub('-apartments$|-gainesville$|-condominiums$','',s)
    for k in dict.fromkeys((c+'-apartments-gainesville',c+'-gainesville',c+'-condos-gainesville')):
        try: t=re.sub(r'\s+',' ',to_text(LA.HX.fetch('https://www.swamprentals.com/'+k),keep_links=False)); m=re.search(r'From \$([\d,]+)(?: / (\w+))?',t); return n,i,m and m.group(0), re.findall(r'(\d|Studio)[^$]{0,60}\$([\d,]+)',t[m.end():])[:5] if m else None
        except Exception: pass
    return n,i,None,None
I=[i for i in by if i in B][:150]
with ThreadPoolExecutor(4) as ex:
    for n,i,m,d in ex.map(f,I):
        if m: print(n[:28],'| swamp',m,d,'| own',sorted({(str(a),c,b) for a,c,b in by[i]},key=lambda x:x[1])[:2],flush=True)
