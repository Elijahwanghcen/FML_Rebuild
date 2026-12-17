"""Amenities for buildings on manager pages, no LLM: phrase rules (amenity_rules.py) on the page's own text + the AppFolio cards of the same address. -> raw/<slug>/amenities.json"""
import json,os,re,sys,glob
from amenity_rules import *
from enrich_site import slugify
import listing_adapters, listing_adapters_extra as LX
CARDS=json.load(open('cache/af_listings.json')); PORT={'nevinsre':'https://nevinsre.appfolio.com/listings','continentalre':'https://continentalre.appfolio.com/listings','fairmount':'https://fairmount.appfolio.com/listings','ethosresidential':'https://ethosresidential.appfolio.com/listings'}
C={p['objectID']:p for p in json.load(open('listing_config.json'))['properties']}
GNB=main_text(open('cache/pages/gnrealty.com/building-amenities').read()) if os.path.exists('cache/pages/gnrealty.com/building-amenities') else ''
ns=[];zero=[]
def body(h,u):
    t=main_text(h)
    if 'continentalrealestate' in u:
        i=t.find('Unit Configurations'); return t[max(0,i-1800):i+1500] if i>0 else ''
    if 'arpm.com' in u:
        i=t.find('Amenities'); return t
    return t
only=set(sys.argv[1:])
for b in json.load(open('roster_final.json')):
    n=b['canonical_name'];s=slugify(n)
    if only and s not in only: continue
    mp=f'raw/{s}/meta.json'; m=json.load(open(mp)) if os.path.exists(mp) else {}
    if m.get('status')=='ok' and not m.get('seed_rule'): continue        # own sites: LLM pass
    found={};pages=[]
    for k,u in (m.get('pages') or {}).items():
        f=f'raw/{s}/{k}.html'
        if os.path.exists(f): scan(body(open(f,errors='replace').read(),u),u,found); pages.append(k)
    p=C.get(s); am=[]
    if p:
        for x in [p]+p['params'].get('sources',[])+([p['params']['prefer']] if p['params'].get('prefer') else []):
            am+=[(a,x['url']) for a in x['params'].get('address_match',[])]
    if s in('park-lane-apartments','waupelani-lofts'): am=[({'park-lane-apartments':'219-229 South Sparks St','waupelani-lofts':'219-221-223-225 Waupelani Dr'}[s],PORT['nevinsre'])]
    for a,u in am:
        for c in CARDS:
            if PORT.get(c['portal'])==u and (LX._addr_matches(c['address'],[a]) or c['address'].startswith(a)): scan(re.sub(r'(Amenities:|Utilities Included:|Appliances:|Appliance|Pet Policy:)',r' | \1',c['text']),u,found); pages.append('appfolio_card')
    if not pages: continue
    json.dump({'slug':s,'amenities':found,'features':{L:sorted(t for t in found if LAYER.get(t)==L) for L in('apartment','community','premium')},'n':len(found),'pages_read':pages,'method':'deterministic (amenities_manager.py)'},open(f'raw/{s}/amenities.json','w'),indent=1)
    ns.append(len(found)); 
    if not found: zero.append(n)
ns.sort(); print(len(ns),'median',ns[len(ns)//2] if ns else 0,'zero',zero)
