"""python3 fix_types.py roster_final.json|roster_enrich.json: types, addresses, alias cleanup that apply_resolutions does not do.
Types: condo = individually owned units; student_housing = by-the-bed or student-branded; else apartment."""
import json,re,sys; sys.path.insert(0,'../../aggregator')
res=json.load(open('resolutions.json'))['resolutions']
ADDR={(r.get('canonical_name') or r['original_name']):r['property_address'] for r in res if r.get('property_address')}
OV={k:(v['lat'],v['lng']) for k,v in json.load(open('coord_overrides.json')).items()}   # parcel-checked pins
XY={r['canonical_name']:(r['lat'],r['lng']) for r in res if r['status']=='ADD' and r.get('lat')}
CONDO=set("Casablanca West|Lockwood Villas|Creekside Villas Condo|Seagle Building|Brick House Villas|Campus Walk Apartments|Eagle Trace Townhomes".split('|'))
NOTCONDO={'Treehouse Village Condominiums','Oakbrook Walk Condominiums'}
STUDENT=set("""Lyons Corner|The Courtyards|College Park at Midtown|Nine31 Apartments|Theory Gainesville|Alsander GNV|College Manor|Hub University|Hub 3rd Ave.|Lark Gainesville|Monarch Gainesville|Alight Gainesville|The Continuum|The Enclave|The Standard at Gainesville|Royal Village|Highbranch Gainesville|The Metropolitan Gainesville|Museum Walk|The Landings|Midtown Apartments|Sweetwater Gainesville|Legacy at The Standard|The Griffin|Oxford Manor|The Wynwood|On20 Apartments|Hideaway Gainesville|Cabana Beach|The Row|University Club|Gainesville Place|Lexington Crossing|Aero on 24th|The Quarters|Windsor Hall Dorms|2nd Avenue Centre|Canopy Apartments|Social 28 Apartments|The Row on 3rd|The Row on 5th|The Row on 7th|Woodbury Row|Campus Circle Gainesville|Zaya Gainesville|StadiumHouse|Ufora Gainesville|Upper Westside|Old Row at Ivy House|Varsity House|Redpoint Gainesville|The Ridge|Cottage Grove at Gainesville|The Polos of Gainesville|Diamond Village|Corry Village|Tanglewood Village|The Viceroy - College Park at Midtown|The Heights - College Park at Midtown|Wildflower""".split('|'))
AD=re.compile(r"sublease|sublet|relet|takeover|\broom|furnish|close to|near |apartment \w{0,3}\d|\bapt\b|unit |building|bedroom|available|looking for|summer 20|\$|private|court$|pool$|renovated|student condo|ready for|[^\x00-\x7f’–°é]|^\d+ |^81 |81 se|fiona|^apartment p$|^lofts oasis of gains|appartments| 4x4|luxury studio|^y-227|miles from|by sorority row",re.I)
for f in sys.argv[1:]:
    R=json.load(open(f)); ch=0
    for b in R:
        n=b['canonical_name']
        t='co_op' if n=='Cooperative Living Organization' else 'student_housing' if n in STUDENT or 'Old Row' in n or n.startswith('Haven at') else 'condo' if (n in CONDO or 'Condominium' in n) and n not in NOTCONDO else 'apartment'
        if b.get('building_type')!=t: b['building_type']=t; ch+=1
        if n in ADDR and b.get('address')!=ADDR[n]: b['address']=ADDR[n]; ch+=1
        a=b.get('address') or ''
        if a and 'Gainesville' not in a: b['address']=a+', Gainesville, FL'; ch+=1
        b['address']=re.sub(r'\s+(Office|Apt\.? ?\S+|# ?\S+|Unit \S+|Ste \S+|Bldg \S+),',',',b['address']) if b.get('address') else b.get('address')
        k=[x for x in b.get('aliases') or [] if not AD.search(x) and x!=n and (n,x)!=('Holly Heights','Holly Heights Apartments')]
        if k!=b.get('aliases'): b['aliases']=k; ch+=1
        if re.search(r"aristarealty|dawnrealty|cmprealestate|crosskeysrealty|alligatorrealty|alligator\.appfolio|amjinc\.com|bosshardtpm|bosshardtrealty|bellaproperties|\.saulsilber|condosingainesville\.com/?$|rentgainesville|knrprop|gainesvilleapt|timark|trimark", b.get('website') or ''):
            b['manager_url']=b['website']; b['website']=None; ch+=1      # a manager's general page, not this building's page
        b.setdefault('student_score',0.0); b.setdefault('tier','C'); b.setdefault('reddit_threads',0); b.setdefault('manager',None)   # ADD rows were never ranked
        if not b.get('coord_method'): b['coord_method']='census_geocoder' if b.get('resolution_status')=='ADD' else 'unknown'; b.setdefault('coord_review',False); ch+=1
        if n in OV and (b.get('lat'),b.get('lng'))!=OV[n]: b['lat'],b['lng']=OV[n]; b['pin_lat'],b['pin_lng']=OV[n]; b['coord_method']='parcel_centroid'; ch+=1
        if n in XY and (not b.get('lat') or (b.get('resolution_status')=='ADD')): b['lat'],b['lng']=XY[n]; b['pin_lat'],b['pin_lng']=XY[n]
    _h={(r.get('canonical_name') or r['original_name']):r.get('publish_hold') for r in json.load(open('resolutions.json'))['resolutions'] if r['status'] in('KEEP','ADD','REVIEW')}
    for b in R: b['publish_hold']=_h.get(b['canonical_name'])
    from common import is_locator
    for b in R:
        if is_locator(b.get('website')) or re.search(r'savvygaines|dawnrealty|bexrealty|condosingainesville',b.get('website') or ''): b['website']=None      # a locator page is not the building's website
    json.dump(R,open(f,'w'),indent=1); print(f,len(R),'changed',ch)
