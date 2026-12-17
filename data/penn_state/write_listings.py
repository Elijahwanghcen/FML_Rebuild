"""raw/<slug>/listings.json for every building from the latest refresh (units_<date>.json), so build_json sees one shape for manager and own-site pins."""
import json,glob,os,sys,collections
import datetime
f=sorted(glob.glob('out/units_20*.json')+glob.glob('refresh/units_20*.json')+glob.glob('units_20*.json'))[-1]; U=json.load(open(f))
by=collections.defaultdict(list)
for u in U: by[u['property_objectID']].append({k:v for k,v in u.items() if k not in('objectID','property_objectID','scraped_at')})
P={p['objectID']:p for p in json.load(open('listing_config.json'))['properties']}; n=pr=0
R={__import__('re').sub(r'[^a-z0-9]+','-',b['canonical_name'].lower()).strip('-'):b for b in json.load(open('roster_final.json'))}
# Continental's site (Duda host) reset every connection from 16:15 on, so five layout-only pins read nothing in the refresh: use the page copy read politely earlier the same day
import sys; sys.path.insert(0,'../../aggregator')
import listing_adapters as LA
from polite import dest
def cached(p):
    f=dest(p['url'])
    if not f.exists() or not f.stat().st_size: return []
    real=LA.HX.fetch; LA.HX.fetch=lambda u,*a,**k: open(dest(u),errors='replace').read()
    try: rr=LA.HX.EXTRACTORS[p['backend']](p['url'],LA._abs_params(p['params']))
    finally: LA.HX.fetch=real
    from enrich_listings import basis
    out=[]
    for r in rr: x=LA.convert(r,p,basis,p['building_type']); x['source_url']=p['url']; x['source_type']='manager_site'; x['adapter']=p['backend']; x['availability']=(x.get('availability') or '')+'; page read 2026-12-15 before the site stopped answering'; out.append(x)
    return out
for o,b in R.items():
    d='raw/'+o; os.makedirs(d,exist_ok=True); p=P.get(o); rows=[r for r in by.get(o,[]) if r['name']!='(extraction failed)']
    rows=[r for r in rows if 'extractor status' not in str(r.get('availability'))]
    if not rows and p and 'continentalrealestate' in p['url']: rows=cached(p)
    fail=bool(by.get(o)) and not rows
    ok=any(r.get('price_min') and not str(r.get('availability')).startswith('Leased, was') for r in rows)   # a last price of a leased plan is not a listed rent
    json.dump(dict(slug=o,extractor_version='penn_state-pins',listings=rows,source='first_party_site' if rows else None,adapter=p and p['backend'],source_config=p and {k:p[k] for k in('backend','url','params')},adapters_tried=[],coverage_flags=['refresh_failed'] if fail else [],price_status='listed' if ok else 'not_publicly_listed'),open(d+'/listings.json','w'),indent=1)
    n+=1; pr+=ok
print(f,'buildings',n,'priced',pr,'rows',len(U))
