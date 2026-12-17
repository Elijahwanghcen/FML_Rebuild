"""Hand-checked pins -> listing_config.json (replace by objectID; a locked pin of mine wins over detection).
   python3 lock_pins.py [--test]   pins from condo feeds + manager portals here, plus pins_*.json written by later passes."""
import sys,json,re,hashlib,glob; sys.path.insert(0,'../../aggregator')
from enrich_site import slugify
from listing_adapters import DOM_BACKENDS as DOM
R={b['canonical_name']:b for b in json.load(open('roster_enrich.json'))}; CR=json.load(open('condo_ranges.json')); FM=json.load(open('feed_match.json'))['match']
D='2026-12-15'   # dawnrealtygainesville.com MLS feed removed 12-15 (personal, non-commercial use notice); back 12-16: Elijah's rule change lets a public brokerage page with only that notice be used for facts, rows tagged source_type locator + source_notice (dawn_realty_rentals); still NOT for photos, websites or amenities
LR=json.load(open('legal_ranges.json'))   # condo -> addresses whose county legal description names that condo (statewide cadastral S_LEGAL)
LRO={a:n for n,v in LR.items() for a in v}
AF=lambda k:f'https://{k}.appfolio.com/listings'
PP=r'\bR(?:oo)?m \d|Bedroom \d\s*,|\bshared\b|1/1 in (?:a )?\d/\d|private bed(?:room)?\b|room for rent|by the bedroom|\bCSU \d'
def pin(n,backend,url,params,st,note=''):
    b=R[n]; p={k:v for k,v in params.items() if k!='location_filter'}
    return {'objectID':slugify(n),'property_name':n,'address':b['address'],'building_type':b['building_type'],'source_id':'src_'+hashlib.sha1(json.dumps([backend,url,p],sort_keys=True).encode()).hexdigest()[:8],
     'backend':backend,'url':url,'params':params,'detected_at':D,'extractor_type':'dom' if backend in DOM else 'http','source_type':st,'locked':True,'locked_from':f'florida_live_verified_{D}','note':note}
def st(a):     # parcel "2735 SW 35TH PL" / roster address -> both spellings the feeds use
    a=re.sub(r'\s+',' ',a.split(',')[0]).strip(); a=re.sub(r'\bSouthwest\b','SW',re.sub(r'\bWest\b','W',a))
    if re.search(r' \d+ (Rd|Ave|St)$',a): a=re.sub(r'(\d+) (Rd|Ave|St)$',lambda m:m[1]+('th' if m[1][-1] not in'123' else {'1':'st','2':'nd','3':'rd'}[m[1][-1]])+' '+m[2],a)
    o=[a]
    for s,l in (('Pl','Place'),('Ter','Terrace'),('Ter','Terr'),('Ct','Court'),('Cir','Circle')): 
        if re.search(rf'\b{s}$',a,re.I): o.append(re.sub(rf'\b{s}$',l,a,flags=re.I))
    return o
P=[]
own={st(b['address'])[0].upper() for b in R.values() if b.get('address')}
cnt={}
for n,o in CR.items():
    for p in o.get('prefixes') or {}: cnt.setdefault(p,set()).add(n)
VS=LR['Victoria Station Condominiums']   # subdivision VICTORIA STATION on the MLS pages
EXTRA={'Creekside Villas Condo':['1515 NW 29 Road','1515 NW 29 Rd'],'Hailey Gardens Condominiums':['2375 SW 42 Way','2375 SW 42nd Way'],'Countryside at the University Condominiums':['4000 SW 23 Street'],'Marchwood Condominiums':['4342 SW 20th Lane','4342 SW 20th Ln'],'University Terrace Condominiums':['3921 SW 34th Streeet'],'Victoria Station Condominiums':VS,'Mill Run Condominiums':['2303 SW 39th Way','2321 SW 39th Way','2318 SW 39th Dr','2318 SW 39th Drive','4018 SW 21st Ln','4018 SW 21st Lane','4025 SW 21st Ln','4025 SW 21st Lane'],'Rockwood Villas Condominiums':['825 SW 55th Terrace','825 SW 55th Ter']}
MG={**{k:('appfolio_units',AF(k)) for k in('universityrealtyfl','exitrealty','ars')},'knrpropertymanagement':('appfolio_units',AF('knrpropertymanagement')),'pepinerealty':('appfolio_units',AF('pepinerealty')),'cornerstonemanagementservices':('buildium_public','https://cornerstonemanagementservices.managebuilding.com/Resident/public/rentals'),
    'amj':('appfolio_units',AF('amj')),'gideonpropertyservices':('appfolio_units',AF('gideonpropertyservices')),'bosshardt':('appfolio_units',AF('bosshardt')),'union':('appfolio_units',AF('union')),'alligator':('appfolio_units',AF('alligator')),
    'goldenrulepropertymanagementllc':('buildium_public','https://goldenrulepropertymanagementllc.managebuilding.com/Resident/public/rentals'),
    'atriummanagement':('appfolio_units',AF('atriummanagement')),'aresrealestateservices':('appfolio_units',AF('aresrealestateservices')),'roselyfemgmt':('appfolio_units',AF('roselyfemgmt')),'aligncommunities':('appfolio_units',AF('aligncommunities')),
    'ihf':('dawn_realty_rentals','https://www.dawnrealtygainesville.com/listing-report/Rental/871682/')}
PAGES={'atriummanagement':4,'universityrealtyfl':3,'exitrealty':3,'ars':3,'knrpropertymanagement':3}   # AppFolio prints 300 cards a page
hits={}
for m in FM:
    for h in m['hit']: hits.setdefault(h,set()).add(m['src'])
hits.setdefault('Hailey Gardens Condominiums',set()).add('union')
for n,b in R.items():
    if b['building_type']!='condo' or n not in CR: continue
    A=list(st(b['address']))
    for p in (CR[n].get('prefixes') or {}):
        if len(cnt[p])==1 and p not in own and p not in VS and LRO.get(p,n)==n: A+=st(p)
    for p in LR.get(n,[]): A+=st(p)
    A+=EXTRA.get(n,[]); seen=set(); A=[a for a in A if not (a.upper() in seen or seen.add(a.upper()))]
    S=[]; DEF=['knrpropertymanagement','universityrealtyfl','exitrealty','ars','pepinerealty','cornerstonemanagementservices']
    for k in DEF+sorted(hits.get(n,set())-set(DEF)):
        be,u=MG[k]; pr={'address_match':A}
        if be=='appfolio_units': pr.update(split_listings=True,per_person_match=PP,pages=PAGES.get(k,1))
        S.append({'backend':be,'url':u,'params':pr})
    P.append(pin(n,'combined_listings',S[0]['url'],{'sources':S},'manager_portal','Individually owned condos: units on the own portals of local managers, matched to the street addresses the parcel records give this complex'))
def mg(n,k,A,split=True):
    if n not in R: print('NOT IN ROSTER',n); return
    be,u=MG[k]; pr={'address_match':A,'split_listings':split,'per_person_match':PP,'pages':PAGES.get(k,1)} if be=='appfolio_units' else {'address_match':A}
    P.append(pin(n,be,u,pr,'locator' if k=='ihf' else 'manager_portal','Dawn Realty rental report, facts only, source_notice on every row' if k=='ihf' else 'Manager portal, exact street address'))
mg('Ansley Terrace Apartments','alligator',['110 NW 9th Terrace','120 NW 9th Terrace','130 NW 9th Terrace'])
mg('Seasons at Midtown','alligator',['102 NW 15th Street']); mg('Center Court Apartments','alligator',['1210 NW 11th Avenue']); mg('University Park Studios','alligator',['1222 NW 8th Avenue']); mg('Bella Vista Apartments','alligator',['1123 SW 5th Avenue'])
mg('Pinnacle Point','amj',['3640 SW 20th Avenue']); mg('St. Croix Apartments','amj',[f'{x} SW 5th Avenue' for x in range(801,860,2)])
mg('Plaza Royale','amj',[f'{x} NW 39th Road' for x in range(355,400)]); mg('Magnolia Street Residences','amj',['20 SE 2nd Place'])
mg('Third Avenue Apartments','bosshardt',['Third Avenue Apartments','305 NE 9th Street']); mg('The Reef','knrpropertymanagement',['622 NW 3rd Ave'])
mg('Deerwood Apartments','atriummanagement',['2220 NW 55th Blvd']); mg('The Grande at Gainesville','atriummanagement',['6315 SW 13th St'])
mg('Bailey Village','ihf',['1303 NW 6th Street','1303 NW 6th St']); mg('Treehouse Village Condominiums','ihf',['109 SE 16th Avenue','109 SE 16th Ave'])
for f in sorted(glob.glob('pins_*.json')):
    for x in json.load(open(f)): P=[p for p in P if p['property_name']!=x['name']]+[pin(x['name'],x['backend'],x['url'],x.get('params') or {},x.get('source_type') or 'first_party',x.get('note',''))]
if __name__=='__main__':
    if '--test' in sys.argv:
        import listing_adapters as LA
        from concurrent.futures import ThreadPoolExecutor
        memo={}; f0=LA.HX.fetch
        def fetch(u,*a,**k):
            if u not in memo: memo[u]=f0(u,*a,**k)
            return memo[u]
        LA.HX.fetch=fetch
        t=0
        for p in P:
            try: r=LA.HX.EXTRACTORS[p['backend']](p['url'],p['params'])
            except Exception as e: print('ERR',p['property_name'],str(e)[:90]); continue
            q=[x for x in r if x.get('base_rent') not in('',None)]; t+=bool(q)
            if q: print(p['property_name'][:30],len(q),sorted({int(float(x['base_rent'])) for x in q})[:5],q[0]['unit_or_floorplan_label'][:40])
        print(len(P),'pins',t,'with rents'); sys.exit()
    c=json.load(open('listing_config.json')); ids={p['objectID'] for p in P}
    _d=json.load(open('plan_drops.json')); LOCIMG=['swamprentals.com','gatorrentals.com','condosingainesville.com','savvygainesville.com','dawnrealtygainesville.com','bexrealty.com']
    for x in P: x['params']=dict(x['params'],drop_images=LOCIMG+_d.get(x['objectID'],[]))
    for x in P:
        if x['objectID'] in('the-griffin','stadiumhouse'): x['params']['drop_rows']=r'^\d-\d Bedroom'      # whole-property range row beside the per-bedroom rows
    for x in P:
        n=x['property_name']
        if 'Old Row' in n or n.startswith('Haven at'): x['note']=(x['note']+'; ' if x['note'] else '')+('rent per person, confirmed by a second source' if n in('Old Row at Rosemary Square',"Old Row at Freddie's Garden",'Old Row at Ivy House') else "rent per person by Elijah's decision of 2026-12-15, not stated on the site")
    c['properties']=[x for x in c['properties'] if x['objectID'] not in ids and x['objectID'] in {slugify(n) for n in R}]+P; json.dump(c,open('listing_config.json','w'),indent=1,ensure_ascii=False); print(len(P),'pins locked;',len(c['properties']),'configs')
