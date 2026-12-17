"""Match every local manager / MLS feed card to roster addresses (and parcel address ranges for condos). -> feed_match.json"""
import sys,json,re; sys.path.insert(0,'../../aggregator')
import listing_adapters as LA, listing_adapters_extra as X, lxml.html
HX=LA.HX
AF={k:f'https://{k}.appfolio.com/listings' for k in('amj','knrpropertymanagement','pepinerealty','gideonpropertyservices','bosshardt','union','alligator','universityrealtyfl','exitrealty','ars','atriummanagement','aresrealestateservices','roselyfemgmt','aligncommunities')}
BU={k:f'https://{k}.managebuilding.com/Resident/public/rentals' for k in('cornerstonemanagementservices','goldenrulepropertymanagementllc','jdrealtyinc')}
cards=[]
def _af_cards(u):
    h=HX.fetch(u); root=lxml.html.fromstring(h); n=1      # AppFolio prints 300 cards a page: follow ?page=k while a next-page link is printed
    while re.search(rf"[?&;]page={n+1}\b",h or '') and n<8:
        n+=1; h=HX.fetch(f"{u}?page={n}"); root.extend(lxml.html.fromstring(h).xpath("//div[contains(@class,'listing-item')]"))
    return root.xpath("//div[contains(@class,'listing-item')]")
for k,u in AF.items():
    for c in _af_cards(u):
        a=X._t(X._first(c,".//*[contains(@class,'js-listing-address')]"))
        if a: cards.append((k,a,X._t(X._first(c,".//*[contains(@class,'js-listing-title')]"))[:80],' '.join(X._t(c).split())[:160]))
for k,u in BU.items():
    for r in HX.EXTRACTORS['buildium_search'](u,{}): cards.append((k,r['unit_or_floorplan_label'],'',f"{r['beds']}bd {r['base_rent']}"))
for c in X._ihf_feed('https://www.dawnrealtygainesville.com/listing-report/Rental/871682/'): cards.append(('ihf',c['addr'],'',f"{c['info']} {c['price']}"))
W=[(r'\bsouthwest\b','sw'),(r'\bnorthwest\b','nw'),(r'\bsoutheast\b','se'),(r'\bnortheast\b','ne'),(r'\bterr(ace)?\b','ter'),(r'\bplace\b','pl'),(r'\bcourt\b','ct'),(r'\bcircle\b','cir'),(r'(\d+)(st|nd|rd|th)\b',r'\1')]
def n(a):
    a=X._addr_norm(a)
    for p,r in W: a=re.sub(p,r,a)
    return ' '.join(a.split())
def base(a):
    m=re.match(r'(\d+)\w?\s+((?:[nsew]{1,2})\s+)?(\S+)(?:\s+(st|ave|rd|pl|ter|dr|blvd|ct|ln|way|cir|pkwy)\b)?',n(a)); return (m[1],(m[2] or '').strip(),m[3],m[4] or '') if m else None
R=json.load(open('roster_enrich.json')); CR=json.load(open('condo_ranges.json')); own={}
for b in R:
    k=base(b['address'] or ''); 
    if k: own.setdefault(k,[]).append(b['canonical_name'])
shared=[('Chase Hollow',),('Woodsedge',)]
rng={}
for nme,o in CR.items():
    for p in o.get('prefixes') or {}:
        k=base(p)
        if k and k not in own: rng.setdefault(k,[]).append(nme)
out=[]; un=[]
for s,a,t,x in cards:
    k=base(a); hit=own.get(k) or []; via='address'
    if not hit and len(rng.get(k,[]))==1: hit=rng[k]; via='parcel range'
    if not hit:
        tl=(t+' '+a).lower(); hit=[b['canonical_name'] for b in R if len(b['canonical_name'])>8 and re.sub(r' (apartments|condominiums|condo|townhomes)$','',b['canonical_name'].lower()) in tl]; via='title'
    (out if hit else un).append({'src':s,'addr':a,'title':t,'text':x,'hit':hit,'via':via,'range_shared':rng.get(k)})
json.dump({'match':out,'unmatched':un},open('feed_match.json','w'),indent=1)
if __name__=='__main__':
    from collections import defaultdict
    g=defaultdict(list)
    for o in out:
        for h in o['hit']: g[h].append((o['src'],o['addr'].split(',')[0],o['via'][0]))
    print(len(cards),'cards',len(out),'matched',len(g),'buildings')
    for h,v in sorted(g.items()): print(h[:32],len(v),sorted({f'{a}:{c}' for a,_,c in v}),v[0][1][:30])
