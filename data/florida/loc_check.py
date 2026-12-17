import sys,re,json
sys.path.insert(0,'../../aggregator')
import throttled_lib, listing_adapters as LA
from webtext import to_text
from concurrent.futures import ThreadPoolExecutor
for u in('https://willowbridgepc.com/properties/oak-isle-cottages-gainesville-florida','https://www.liveoakisle.com/','https://www.liveoakisle.com/contact','https://mayfairgainesville.com/'):
    try: h=LA.HX.fetch(u); print(u,sorted(set(re.findall(r'29\.\d{3,}',h)))[:4],sorted(set(re.findall(r'-82\.\d{3,}',h)))[:4])
    except Exception as e: print(u,str(e)[:50])
B={b['objectID']:b for b in json.load(open('out/buildings.json'))}; U=json.load(open('out/units_2026-12-15.json')); U=U if isinstance(U,list) else U['units']
by={}
for r in U:
    if r.get('price_min') and 'locator' not in str(r.get('source_type')): by.setdefault(r['property_objectID'],[]).append((r.get('beds') or r.get('bedrooms'),r['price_min'],r.get('rent_basis')))
def f(i):
    n=B[i].get('name') or B[i].get('canonical_name'); s=re.sub(r'[^a-z0-9]+','-',n.lower()).strip('-')
    for k in dict.fromkeys((s,s+'-apartments',re.sub('-apartments$','',s))):
        try: t=re.sub(r'\s+',' ',to_text(LA.HX.fetch('https://gatorrentals.com/%s/'%k),keep_links=False)); a=t.find('Total Rent'); b=t.find('Map & Location'); return n,i,[int(x.replace(',','')) for x in re.findall(r'\$([\d,]+)',t[a:b])] if a>0 else []
        except Exception: pass
    return n,i,None
I=[i for i in by if i in B][:120]; print(len(I))
with ThreadPoolExecutor(4) as ex:
    for n,i,m in ex.map(f,I):
        if m and max(m)>0: print(n[:28],'| locator',sorted(set(x for x in m if x))[:7],'| own',sorted({(str(a),c,b) for a,c,b in by[i]},key=lambda x:x[1])[:4],flush=True)
