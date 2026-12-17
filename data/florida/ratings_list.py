import json,re,sys; sys.path.insert(0,'../../aggregator')
from common import name_sim
import unpriced as X
D=json.load(open('private/places_enrich.json')); D=D.get('buildings',D)
R={X.slugify(b['canonical_name']):b for b in X.R}; GEN=re.compile(r'\b(the|apartments?|condominiums?|condos?|condo|townhomes?|gainesville|fl|florida|luxury|student|living|housing|at|of|in|on|by|and|llc|homes|residences)\b|[^a-z0-9 ]')
k=lambda s:' '.join(sorted(GEN.sub(' ',s.lower().replace('&',' ')).split()))
n=r=0; chk=[]
for s,x in D.items():
    g=x.get('google_name') if isinstance(x,dict) else None
    if not g or s not in R: continue
    n+=1; r+=x.get('google_rating') is not None
    if any(k(a)==k(g) for a in [R[s]['canonical_name']]+list(R[s]['aliases'])): continue
    chk.append((s,g,x.get('google_rating'),x.get('google_rating_count'),x.get('rating_match'),R[s]['address'].split(',')[0]))
if __name__=='__main__':
    print('matched',n,'rated',r,'to read by hand',len(chk))
    for c in chk: print(*[str(v)[:60] for v in c],sep=' | ')
