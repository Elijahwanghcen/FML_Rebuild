import json,sys,collections
sys.path.insert(0,'../../aggregator')
from enrich_site import slugify
u=json.load(open(sorted(__import__('glob').glob('out/units_2026-*.json'))[-1])); pr=collections.Counter(); ly=collections.Counter()
for x in u:
    s=x['property_objectID']; n=x.get('name') or ''
    if x.get('price_min') is not None: pr[s]+=1
    if not n.startswith('(') : ly[s]+=1
R=json.load(open('roster_enrich.json')); cfg={p['objectID']:p['backend'] for p in json.load(open('listing_config.json'))['properties']}; out=collections.defaultdict(list)
for b in R:
    s=slugify(b['canonical_name']); k='hold' if b.get('publish_hold') else 'priced' if pr[s] else 'layouts' if ly[s] else ('nolisting_pin' if s in cfg else 'no_config'); out[k].append((b['canonical_name'],b['address'].split(',')[0],(b.get('website') or '')[:60]))
for k,v in out.items(): print(k,len(v)); 
if len(sys.argv)>1:
    for k in ('layouts','nolisting_pin','no_config'): print('##',k); [print('  ',*x,sep=' | ') for x in out[k]]
