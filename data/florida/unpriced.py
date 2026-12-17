import json,glob,sys; sys.path.insert(0,'../../aggregator')
from enrich_site import slugify
from collections import defaultdict
U=json.load(open(sorted(glob.glob('out/units_20*.json'))[-1])); R=json.load(open('roster_enrich.json')); C={p['objectID']:p for p in json.load(open('listing_config.json'))['properties']}
by=defaultdict(list)
for u in U: by[u['property_objectID']].append(u)
P=lambda v:any(x.get('price_min') not in('',None) or x.get('base_rent') not in('',None) for x in v)
pr=[b for b in R if P(by[slugify(b['canonical_name'])])]; un=[b for b in R if b not in pr]
if __name__=='__main__':
    print('priced',len(pr),'unpriced',len(un),'of which condo',sum(b['building_type']=='condo' for b in un))
    for b in un:
        s=slugify(b['canonical_name']); p=C.get(s)
        if b['building_type']=='condo' or (p or {}).get('backend')=='entrata_pp': continue
        print(b['canonical_name'][:34],'|',(b['address'] or '').split(',')[0][:24],'|',(p or {}).get('backend'),len(by[s]),'|',(b.get('website') or '-').replace('https://','').replace('http://','').replace('www.','')[:52])
