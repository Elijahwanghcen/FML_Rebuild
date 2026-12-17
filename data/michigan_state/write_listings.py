"""raw/<slug>/listings.json for every building from the latest refresh (units_<date>.json), so build_json sees one shape for manager and own-site pins."""
import json,glob,os,sys,collections
import datetime
f=sorted(glob.glob('out/units_20*.json')+glob.glob('refresh/units_20*.json')+glob.glob('units_20*.json'))[-1]; U=json.load(open(f))
by=collections.defaultdict(list)
for u in U: by[u['property_objectID']].append({k:v for k,v in u.items() if k not in('objectID','property_objectID','scraped_at')})
P={p['objectID']:p for p in json.load(open('listing_config.json'))['properties']}; n=pr=0
R={__import__('re').sub(r'[^a-z0-9]+','-',b['canonical_name'].lower()).strip('-'):b for b in json.load(open('roster_final.json'))}
for o,b in R.items():
    d='raw/'+o; os.makedirs(d,exist_ok=True); p=P.get(o); rows=[r for r in by.get(o,[]) if r['name']!='(extraction failed)']
    fail=bool(by.get(o)) and not rows
    ok=any(r.get('price_min') and not str(r.get('availability')).startswith('Leased, was') for r in rows)   # a last price of a leased plan is not a listed rent
    json.dump(dict(slug=o,extractor_version='michigan-pins',listings=rows,source='first_party_site' if rows else None,adapter=p and p['backend'],source_config=p and {k:p[k] for k in('backend','url','params')},adapters_tried=[],coverage_flags=['refresh_failed'] if fail else [],price_status='listed' if ok else 'not_publicly_listed'),open(d+'/listings.json','w'),indent=1)
    n+=1; pr+=ok
print(f,'buildings',n,'priced',pr,'rows',len(U))
