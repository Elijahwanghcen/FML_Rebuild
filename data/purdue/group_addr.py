"""Group AppFolio rows + directory rows + apartment parcels by street address -> cache/addr_table.json."""
import json,re,collections
from pathlib import Path
D=Path(__file__).resolve().parent
AB={'street':'st','avenue':'ave','road':'rd','drive':'dr','lane':'ln','court':'ct','place':'pl','boulevard':'blvd','parkway':'pkwy','circle':'cir','terrace':'ter','trail':'trl',
 'north':'n','south':'s','east':'e','west':'w','marstellar':'marsteller','saint':'st','first':'1st','fourth':'4th'}
def key(a):
    a=(a or '').lower().split(', west laf')[0].split(', laf')[0].split(' west lafayette')[0]
    a=re.sub(r'½|1/2','',a); a=re.split(r'\s+-\s*|\s*,|\s+(?:unit|apt|suite|ste)\b|#|;',a)[0]
    t=re.sub(r'[^a-z0-9\- ]',' ',a).split()
    if not t: return None
    if not re.match(r'^\d',t[0]): return None
    t=[AB.get(x,x) for x in t]
    n=t[0].split('-')[0]; rest=[x for x in t[1:] if x not in('n','s','e','w','st','ave','rd','dr','ln','ct','pl','blvd','pkwy','cir','ter','trl','way','avenue') and not re.match(r'^\d+$',x)]
    d=[x for x in t[1:3] if x in('n','s','e','w')][:1]
    return f"{n}|{(d or [''])[0]}|{' '.join(rest[:2])}"
def loose(k): a,b,c=k.split('|'); return a+'|'+c
if __name__=='__main__':
    T=collections.defaultdict(lambda:{'af':[],'ocp':[],'parcel':[]})
    for r in json.load(open(D/'cache/af_listings.json')):
        k=key(r['address']); 
        if k: T[loose(k)]['af'].append((r['portal'],r['address'],r['title'],r.get('RENT'),r.get('Bed / Bath')))
    for r in json.load(open(D/'cache/ocp_rows.json')):
        g=r['g']; k=key(g.get('a'))
        if k: T[loose(k)]['ocp'].append((r['name'],g.get('a'),g.get('lat'),g.get('lng'),r['id']))
    for p in json.load(open(D/'cache/parcels.json')):
        k=key(p['dlgf_prop_address'])
        if k: T[loose(k)]['parcel'].append((p['dlgf_prop_class_code'],p['dlgf_prop_address'],p['dlgf_prop_address_city'],p['latitude'],p['longitude']))
    out={k:v for k,v in T.items() if v['af'] or v['ocp'] or any(x[0] in('401','402','403') for x in v['parcel'])}
    json.dump(out,open(D/'cache/addr_table.json','w')); print(len(out))
