"""Locked pins for buildings on a manager's portfolio feed -> cache/pins_manager.json; each is run once here and only kept when it returns rows.
Own-site buildings are left to enrich_listings. Output merges into listing_config.json by merge_pins.py."""
import json,sys,re,hashlib,os,time
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'../../aggregator')
import listing_adapters as LA, http_extractors as HX
from enrich_site import slugify
from build_master import key
M={x['name']:x for x in json.load(open('cache/manual_full.json'))}
R=json.load(open('roster_final.json'))
LIVE='uiuc_live_verified_2026-12-15'
def sid(b,u,p): return 'src_'+hashlib.sha1(json.dumps([b,u,{k:v for k,v in p.items() if k!='location_filter'}],sort_keys=True).encode()).hexdigest()[:8]
PM_ROWS=json.load(open('cache/mgr_rows.json'))
E={}   # building key -> all manager pages seen for it
for r in PM_ROWS: E.setdefault((r['city'] or 'Champaign',key(r['address'].split(',')[0])),[]).append(r)
ROL=json.load(open('cache/roland_index.json')); ROLK={}
for x in ROL: ROLK.setdefault(key(re.sub(r'\s*-\s*\S+$','',x['name'])),set()).add(re.sub(r'\s*-\s*\S+$','',x['name']))
IMG=json.load(open('cache/greenst_plan_images.json')) if os.path.exists('cache/greenst_plan_images.json') else {}
UGB=json.load(open('cache/ug_not_plans.json')); UGP=json.load(open('cache/mgr/ug_getallproperties.json'))['properties']
PORTAL={'Smile Student Living':'https://fairlawn.appfolio.com/listings','JSJ Management':'https://jsjproperty.appfolio.com/listings','Weiner Companies':'https://weinercompanies.appfolio.com/listings','Royse + Brinkmeyer':'https://roysebrinkmeyer.appfolio.com/listings','Community Property Management':'https://campuspm.appfolio.com/listings','CPM':'https://campuspm.appfolio.com/listings','Fairlawn':'https://fairlawn.appfolio.com/listings'}
B=r'(?P<beds>Studio|\d)\s*(?:Bed(?:room)?s?)?(?:\s*\([^)]*\)| \+ \w+)?'
RAM=dict(fetch='http',section=['Schedule a Showing','Contact Us Today'],empty_label='page is live; no unit type is listed today',patterns=[
 dict(pattern=r"(?:VIEW FULL DETAILS|Schedule a Showing|Call Now)(?: \(img:[^)]*(?:\([^)]*\))?[^)]*\))* (?P<name>(?:(?!VIEW FULL|\(img|Schedule|Call Now).){0,60}?(?P<b>Studio|\d Bed)(?:(?!VIEW FULL|Bath).){0,40}?(?P<baths>[\d.]+) Bath) \$?(?P<price>[\d,]{3,6}) (?:per bed(?:room)?)\b",price_basis='base',note='per bed'),
 dict(pattern=r"(?:VIEW FULL DETAILS|Schedule a Showing|Call Now)(?: \(img:[^)]*(?:\([^)]*\))?[^)]*\))* (?P<name>(?:(?!VIEW FULL|\(img|Schedule|Call Now).){0,60}?(?:[2-9] Bed)(?:(?!VIEW FULL|Bath).){0,40}?(?P<baths>[\d.]+) Bath) \$?(?P<price>[3-7]\d\d) per ?/?(?:month|mo)\b",price_basis='base',note="per person (the page says per month; the figure only fits a by-the-bed price, as on the manager's other pages)"),
 dict(pattern=r"(?:VIEW FULL DETAILS|Schedule a Showing|Call Now)(?: \(img:[^)]*(?:\([^)]*\))?[^)]*\))* (?P<name>(?:(?!VIEW FULL|\(img|Schedule|Call Now).){0,60}?(?:Studio|\d Bed)(?:(?!VIEW FULL|Bath).){0,40}?(?P<baths>[\d.]+) Bath) \$?(?P<price>[\d,]{3,6}) per ?/?(?:month|mo)\b",price_basis='base'),
 dict(pattern=r"(?:VIEW FULL DETAILS|Schedule a Showing|Call Now)(?: \(img:[^)]*(?:\([^)]*\))?[^)]*\))* (?P<name>(?:(?!VIEW FULL|\(img|Schedule|Call Now).){0,60}?(?:Studio|\d Bed)(?:(?!VIEW FULL|Bath).){0,40}?(?P<baths>[\d.]+) Bath) Leased",note='leased')])
WAM=dict(fetch='http',section=['Description','412 W. Clark'],empty_label='page is live; no plan is listed today',patterns=[
 dict(pattern=r"\$(?P<price>[\d,]{3,6}) – (?P<name>[^:$]{4,60}?/ (?P<baths>[\d.]+) Bath[^:$]{0,20}):",price_basis='base'),
 dict(pattern=r"Leased – (?P<name>[^:$]{4,60}?/ (?P<baths>[\d.]+) Bath[^:$]{0,20}):",note='leased')])
COL=dict(fetch='http',patterns=[dict(pattern=r"(?P<name>(?P<beds>\d) Bedroom ?/ ?(?P<baths>[\d.]+) Bath \w+)(?: \(img:[^)]*\))? (?P<sqft>[\d,]+) sq\. ?ft\.? ?Price Range:? \$ ?(?P<price>[\d,.]+) ?- ?\$? ?(?P<price_hi>[\d,.]+)",price_basis='advertised_range')])
MHM=dict(fetch='http',section=['Price Per Person','Price Includes'],empty_label='page is live; no price is listed today',patterns=[
 dict(pattern=r"(?P<name>(?P<beds>Studio|\d) ?Bed(?:room)?s?(?: ?/ ?(?P<baths>[\d.]+) ?Bath)?[^$]{0,25}?)\s*(?:From )?\$(?P<price>[\d,]{3,6})(?: ?- ?\$(?P<price_hi>[\d,]{3,6}))?",price_basis='advertised_range',note='per person')])
TLT=dict(fetch='http',section=['Openings here',''],empty_label='building page is live; no opening is listed today',patterns=[
 dict(pattern=r"Available (?P<name>\S{1,12}) (?P<beds>Studio|\d) ?(?:bed)? · (?P<baths>[\d.]+) bath · \$(?P<price>[\d,]{3,6})/mo",label='#{name}',price_basis='listed_unit',note='listed unit (price for this unit only)')])
def TX(pats,**k): return dict(fetch=k.pop('fetch','http'),no_page_images=True,patterns=pats,**k)
BP=r"(?P<beds>Efficiency|\d) (?P<baths>[\d.]+) \$(?P<price>[\d,]+)(?: - \$(?P<price_hi>[\d,]+))?"
def bailey(a): return ('text_rows','https://baileyapartments.com/amenities/',TX([dict(pattern=a+' '+BP,label='{beds} Bedroom / {baths} Bath',price_basis='advertised_range',note='from the manager price table headed 2025-2026')]))
TWO=r"(?P<a>\$(?P<price>[\d,]+) First Floor \$(?P<price_hi>[\d,]+) Second Floor)"
SMALL={ '901 W Springfield Ave':bailey('901 W Springfield'),'911 W Springfield Ave':bailey('911 W Springfield'),'1010 W Springfield Ave':bailey('1010 W Springfield'),'111 S Lincoln Ave':bailey('111 S Lincoln'),
'715 S Randolph St':('text_rows','https://nevesgroup.managebuilding.com/Resident/public/home',TX([dict(pattern=r'(?P<name>715 S Randolph[^$]{0,60})\$(?P<price>[\d,]+)',price_basis='listed_unit')],fetch='auto',empty_label='manager portal is live; no unit of this building is listed today')),'511 W Oregon Ave':('text_rows','https://nevesgroup.managebuilding.com/Resident/public/home',TX([dict(pattern=r'(?P<name>511 W Oregon[^$]{0,60})\$(?P<price>[\d,]+)',price_basis='listed_unit')],fetch='auto',empty_label='manager portal is live; no unit of this building is listed today')),
'1006 W Springfield Ave':('text_rows','https://baileyapartments.com/apartment/1006-w-springfield/',TX([dict(pattern=r"(?P<name>(?P<beds>\d) bdrm / (?P<baths>\d) bath)")])),
'705 S First St':('text_rows','https://tricountymg.com/property/705-s-first/',TX([dict(pattern=r"3 bedroom 4 bed/2 bath 4 bed/2 bath & W/D \$(?P<price>[\d,]+)",name='3 bedroom / 1.5 bath',beds='3',baths='1.5',note='2027-2028 rate per unit'),dict(pattern=r"3 bedroom 4 bed/2 bath 4 bed/2 bath & W/D \$[\d,]+ \$(?P<price>[\d,]+)",name='4 bed / 2 bath',beds='4',baths='2',note='2027-2028 rate per unit'),dict(pattern=r"3 bedroom 4 bed/2 bath 4 bed/2 bath & W/D \$[\d,]+ \$[\d,]+ \$(?P<price>[\d,]+)",name='4 bed / 2 bath & W/D',beds='4',baths='2',note='2027-2028 rate per unit')])),
'Locust III':('text_rows','https://tricountymg.com/property/locust-iii/',TX([dict(pattern=r"Studio 1 bedroom 4 bedroom\(2-4 person\) LEASED LEASED \$(?P<price>[\d,]+)",name='4 bedroom (2-4 person)',beds='4',note='906 S Locust, 2027-2028'),dict(pattern=r"(?P<name>Studio) 1 bedroom 4 bedroom\(2-4 person\) LEASED",beds='0',note='leased'),dict(pattern=r"Studio (?P<name>1 bedroom) 4 bedroom\(2-4 person\) LEASED LEASED",beds='1',note='leased')])),
'511 W Nevada Ave':('text_rows','https://cmtapartments.com/511nevada',TX([dict(pattern=r"Apartment (?P<name>#\d) \([^,)]*, (?P<beds>\d) bedrooms?\)",note='no unit is available today')])),
'1010 S Anderson Ave':('text_rows','https://cmtapartments.com/1010anderson',TX([dict(pattern=r"Apartment (?P<name>#\d) \([^,)]*, (?P<beds>\d) bedrooms?\)",note='no unit is available today')],empty_label='page is live; the manager says no units are available')),
'Barrington Apartments':('text_rows','https://www.champaign-apartments.net/barrington',TX([dict(pattern=r"(?P<name>(?P<beds>\d) Bedroom/(?P<baths>[\d.]+) Bath)[ |\w]*? "+TWO,price_basis='advertised_range',note='first floor / second floor')],fetch='auto')),
'Carisbrooke Apartments':('text_rows','https://www.champaign-apartments.net/carisbrooke',TX([dict(pattern=r"(?P<name>(?P<beds>\d) Bedroom/(?P<baths>[\d.]+) Bath)[ |\w]*? "+TWO,price_basis='advertised_range',note='first floor / second floor')],fetch='auto')),
'The Hickory Street Apartments':('text_rows','https://rdi.properties/uptown-on-columbia',TX([dict(pattern=r"(?P<name>(?<= )\d{3}) (?P<beds>\d) (?P<baths>\d) (?P<sqft>\d{3,4}) Not Applicable off site lot.{0,90}? LEASED",label='#{name}',note='leased')])),
'Crestview Apartments':('appfolio_plan_ads','https://homeonerealty.appfolio.com/listings',dict(address_match=['1806 S Cottage Grove Ave'],city='Urbana',unit_cards=True,no_page_images=True)),
'Mapleview Apartments':('appfolio_plan_ads','https://homeonerealty.appfolio.com/listings',dict(address_match=['1806 W William St'],city='Champaign',unit_cards=True,no_page_images=True))}
def moisson(u): return ('text_rows',u,TX([dict(pattern=r"\d+ - (?P<name>(?P<beds>Studio|One|Two|Three)(?: Bedroom)? (?P<bw>One) Bath)(?: \w+)? Units?(?:.{0,12}?Large (?P<sqft>\d{3,4}) square feet)?",baths='1',note='no rent or opening on the page')],empty_label='building page is live; it shows no rent or opening'))
def street(a): return a.split(',')[0]
def pins(b):
    x=M.get(b['canonical_name']); 
    if not x: return []
    if x['name'] in SMALL: return [SMALL[x['name']]]
    if x['manager']=='Moisson Properties': return [moisson(b['website'])]
    m=x['manager']; u=b.get('website') or ''; host=urlparse(u).netloc; out=[]
    ks=x['members'] or [key(street(x['address']))]
    gs=[r for k in ks for r in E.get((x['city'],k),[]) if r['manager']=='Green Street Realty']
    ug=[r for k in ks for r in E.get((x['city'],k),[]) if r['manager']=='University Group']
    if gs:
        sl=list(dict.fromkeys(r['url'].rstrip('/').rsplit('/',1)[1] for r in gs)); pi={}
        for s in sl: pi.update(IMG.get(s,{}))
        out.append(('greenst_property_json',gs[0]['url'],dict(slug=sl if len(sl)>1 else sl[0],no_page_images=True,**({'plan_images':pi} if pi else {}))))
    if ug:
        sl=list(dict.fromkeys(r['url'].rsplit('/',1)[1] for r in ug))
        bad=[f for f in UGB if any(f==d['floor_plan'] for q in UGP if q['seo_url'] in sl for d in q['property_details'])]
        out.append(('ugroup_property_json',ug[0]['url'],dict(seo_url=sl if len(sl)>1 else sl[0],no_page_images=True,**({'not_plans':bad} if bad else {}))))
    if host=='jsmliving.com': out.append(('jsm_building_units',u,dict(no_page_images=True)))
    ad=sorted({n for k in ks for n in ROLK.get(k,())})
    if ad and m in('Roland Realty',): out.append(('roland_unit_index','https://www.roland-realty.com/for-rent/available-fall/all-unit-listings',dict(address_match=ad,no_page_images=True)))
    if host=='ramshaw.com': out.append(('text_rows',u,dict(RAM,no_page_images=True)))
    if 'wamplerapartments' in host: out.append(('text_rows',u,dict(WAM,no_page_images=True)))
    if 'colony-property' in host: out.append(('text_rows',u,dict(COL,no_page_images=True)))
    if 'mhmproperties' in host: out.append(('text_rows',u,dict(MHM,no_page_images=True)))
    if 'tltproperties' in host: out.append(('text_rows',u,dict(TLT,no_page_images=True)))
    if m in PORTAL:
        am=list(dict.fromkeys([street(x['address'])]+[a for a in x['aliases'] if re.match(r'\d',a)]+[' '.join(w.upper() if len(w)==1 else w.capitalize() for w in k.split()) for k in ks if k]))
        out.append(('appfolio_plan_ads',PORTAL[m],dict(address_match=am,city=x['city'],no_page_images=True,**({'per_person':True} if m=='Smile Student Living' else {'unit_cards':True}))))
    return out
def run(b):
    res=[]
    for bk,u,p in pins(b):
        try: rows=HX.EXTRACTORS[bk](u,p) or []; st='ok'
        except Exception as e: rows=[]; st=repr(e)[:150]
        pr=sum(1 for r in rows if r['base_rent']!=''); pl=sum(1 for r in rows if not r['unit_or_floorplan_label'].startswith('('))
        res.append(dict(backend=bk,url=u,params=p,status=st,rows=len(rows),plans=pl,priced=pr,labels=[(r['unit_or_floorplan_label'],r['base_rent'],r['availability'][:80]) for r in rows[:6]]))
    return b,res
if __name__=='__main__':
    only=sys.argv[1:] 
    for k in('greenst','ugroup','roland'): pass
    out=[]; miss=[]
    with ThreadPoolExecutor(3) as ex:
        for b,res in ex.map(run,[b for b in R if not only or M.get(b['canonical_name'],{}).get('manager') in only]):
            if not res: miss.append(b['canonical_name']); continue
            best=max(res,key=lambda r:(r['priced']>0,r['plans']>0,r['rows']>0,r['priced'],r['plans']))
            btype='apartment' if b['building_type'] in('student_housing','condo') else b['building_type']
            out.append(dict(objectID=slugify(b['canonical_name']),property_name=b['canonical_name'],address=b['address'],building_type=btype,source_id=sid(best['backend'],best['url'],best['params']),backend=best['backend'],url=best['url'],params=best['params'],locked=True,source_type='first_party_site',locked_from=LIVE,extractor_type='http',_test={k:best[k] for k in('status','rows','plans','priced','labels')},_manager=M[b['canonical_name']]['manager'],_alts=[(r['backend'],r['priced'],r['plans']) for r in res if r is not best]))
    json.dump(out,open('cache/pins_manager.json' if not only else 'cache/pins_test.json','w'),indent=1)
    from collections import defaultdict
    T=defaultdict(lambda:[0,0,0,0])
    for p in out: t=T[(p['_manager'],p['backend'])]; t[0]+=1; t[1]+=p['_test']['priced']>0; t[2]+=p['_test']['plans']>0; t[3]+=p['_test']['rows']==0
    for k,v in sorted(T.items(),key=lambda z:-z[1][0]): print(k,'n/priced/plans/zero',v)
    print('no pin:',len(miss)); print('ZERO:',[(p['property_name'],p['backend'],p['url'],p['_test']['status']) for p in out if p['_test']['rows']==0][:60])
