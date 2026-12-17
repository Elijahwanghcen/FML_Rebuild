import json,csv,re,unpriced as X
from collections import Counter,defaultdict
B=json.load(open('out/buildings.json')); H={b['objectID'] for b in B if b.get('publish_hold')}; P=json.load(open('out/photos.json')); PR={X.slugify(b['canonical_name']) for b in X.pr}; ids=[b['objectID'] for b in B]; live=[i for i in ids if i not in H]
g={i:len((P.get(i) or {}).get('gallery') or []) for i in ids}; site={b['objectID']:b['website_url'] for b in B}
real=lambda i:[x for x in X.by.get(i,[]) if not str(x['name']).startswith('(')]
WHY={'the-row':'only_stock','the-row-on-5th':'only_stock','the-row-on-7th':'only_stock','cooperative-living-organization':'only_stock','hickory-place-apartments':'only_stock','social-28-apartments':'only_stock','rockwood-villas-condominiums':'no_site_found'}
rs={i:WHY.get(i) or ('wrong_entity' if i in('college-view','college-studios','arbor-east-apartments','arbor-apartments','university-terrace-west-condominiums','campus-edge-condominiums') else 'no_site_found' if not site[i] else 'site_has_no_photos') for i in live if g[i]<3}
json.dump(rs,open('photo_reasons.json','w'),indent=1)
L=[i for i in live if i not in PR]
print('kept',len(ids),'held',len(H),'live',len(live),'| priced live',len([i for i in live if i in PR]),'layouts only',sum(bool(real(i)) for i in L),'nothing',[i for i in L if not real(i)])
U=[x for x in X.U if not str(x['name']).startswith('(')]; Ul=[x for x in U if x['property_objectID'] not in H]
for n,u in(('all',U),('live',Ul)): print(n,'plans',len(u),'priced',sum(x.get('price_min') not in('',None) for x in u),'images',sum(bool(x.get('layout_image_url')) for x in u))
c=list(X.C.values()); print('configs',len(c),'locked',sum(bool(x.get('locked')) for x in c),Counter(x.get('source_type') for x in c),'basis',Counter(x['rent_basis'] for x in Ul))
print('photos 3+',sum(g[i]>=3 for i in live),'1-2',sum(0<g[i]<3 for i in live),'0',sum(g[i]==0 for i in live),Counter(rs.values()),'total',sum(g[i] for i in live))
D=json.load(open('private/places_enrich.json')); print('live walks',sum(bool((D.get(i) or {}).get('walk_min')) for i in live),'ratings',sum((D.get(i) or {}).get('google_rating') is not None for i in live),'no walk',[i for i in live if not (D.get(i) or {}).get('walk_min')],'| all: walks',sum(bool(x.get('walk_min')) for x in D.values()),'rated',sum(x.get('google_rating') is not None for x in D.values()))
A={b['objectID']:b['n_amenities'] for b in B}; print('amenities>=5',sum(A[i]>=5 for i in live),'1-4',sum(0<A[i]<5 for i in live),'0',sum(A[i]==0 for i in live))
m=defaultdict(lambda:[0,0.0])
for r in csv.DictReader(open('places_call_log.csv')): m[r['endpoint']][0]+=1; m[r['endpoint']][1]+=float(r['est_usd'] or 0)
print({k:(v[0],round(v[1],2)) for k,v in m.items()},round(sum(v[1] for v in m.values()),2))
print('unpriced pass',Counter(x['verdict'] for x in json.load(open('unpriced_pass.json'))))
