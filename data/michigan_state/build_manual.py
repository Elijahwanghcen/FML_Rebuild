"""Hand list: every multi-unit building on a local manager's own list (read whole, 2026-12-15) -> cand_manual.json.
Left out on unit count: CCM 325 Grove (4), 226 Beal (3), 114 Linden (3), 122 Stoddard (3), 1155 E Saginaw (3); Hagan 404 Evergreen (3);
PHG Beal Street House / Magnolia House / Ridgeway / Chief Okemos (houses or far); Cuddeback duplexes; McCardel duplexes. Pin: county parcel."""
import json,re,sys; from pathlib import Path
D=Path(__file__).resolve().parent; sys.path.insert(0,str(D.parents[1]/'aggregator')); from common import norm_addr, campus, haversine_m
P={}
for k,v in json.load(open(D/'cache/parcel_index.json')).items():
    for x in v: P.setdefault((x[6].upper(),k),(x[2],x[3],x[4]))
CR='https://www.cronmgt.com/'; CC='https://ccmleasing.com/property-listings/'; HG='https://www.hrirentals.com/'; HU='https://hudginsrealty.com/hudgins-realty-apartments/'; MT='https://mth.appfolio.com/listings'; PH='https://primehousinggroup.com/property/'; SC='https://www.spartan.coop/house/'; VI='https://victoryeastlansing.com/'; CF='https://choosefoundation.com/'; CU='https://www.cuddebackrealestate.com/properties/index.html'
ROWS=[l.split('|') for l in f"""Treehouse West|234 Center St|{CR}thw|Cron Management
Treehouse West II|227 Beal St|{CR}thw2|Cron Management
Treehouse South|818 S Harrison Rd|{CR}treehouse-south|Cron Management
Treehouse North|451 Evergreen Ave|{CR}treehouse-north|Cron Management
The Avenue|911 Marigold Ave|{CR}the-avenue|Cron Management
Maplewood Apartments|458 Evergreen Ave|{CR}maplewood|Cron Management
Stonehouse Village|605 E Grand River Ave|{CR}stonehouse-village|Cron Management
Stonehouse Village II|623 E Grand River Ave|{CR}stonehouse-village-ii|Cron Management
Campus Gate|645 E Grand River Ave|{CR}campus-gate|Cron Management
The Residences|211 Ann St|{CR}residences|Cron Management
St. Anne Lofts|213 Ann St|{CR}stanne|Cron Management
565 Building|565 E Grand River Ave|{CR}565-building|Cron Management
The Element|903 E Grand River Ave|{CR}the-element|Cron Management
Fairway Lane Apartments|1001 Fairway Ln|{CR}fairway-lane|Cron Management
1200 E Grand River|1200 E Grand River Ave|{CC}|Campus Community Management
241 Louis|241 Louis St|{CC}|Campus Community Management
348 Oakhill|348 Oakhill Ave|{CC}|Campus Community Management
240 E Michigan|240 E Michigan Ave|{CC}|Campus Community Management
215 Louis|215 Louis St|{CC}|Campus Community Management
137 Louis|137 Louis St|{CC}|Campus Community Management
431 Abbot|431 Abbot Rd|{CC}|Campus Community Management
421 Abbot|421 Abbot Rd|{CC}|Campus Community Management
133 Durand|133 Durand St|{CC}|Campus Community Management
316 Gunson|316 Gunson St|{CC}|Campus Community Management
513 Hillcrest|513 Hillcrest Ave|{CC}|Campus Community Management
335 Linden|335 Linden St|{CC}|Campus Community Management
915 Lilac|915 Lilac Ave|{CC}|Campus Community Management
609 W Grand River|609 W Grand River Ave|{CC}|Campus Community Management
Durand Apartments|128 Durand St|{HG}DurandApartments.html|Hagan Realty
136 Durand|136 Durand St|{HG}136Durand.html|Hagan Realty
Dean Apartments|427 Grove St|{HG}Dean.html|Hagan Realty
Appletree Apartments|126 Orchard St|{HG}126Orchard.html|Hagan Realty
125 N Hagadorn|125 N Hagadorn Rd|{HG}125-N-Hagadorn.html|Hagan Realty
911 E Grand River|911 E Grand River Ave|{HG}911.html|Hagan Realty
Albert Townhomes|517 Albert Ave|{HG}Albert-Townhomes.html|Hagan Realty
129 Gunson Street Apartments|129 Gunson St|{HU}|Hudgins Realty
225 Division Street Apartments|225 Division St|{HU}|Hudgins Realty
Abbot Manor|910 Abbot Rd|{MT}|MTH Management
Waterfront Apartments|1600 E Grand River Ave|{MT}|MTH Management
1410 Old Canton|1410 Old Canton Ln|{MT}|MTH Management
Pleasant View|315 W Grand River Ave|{MT}|MTH Management
Highland Apartments|144 Highland Ave|https://liveathighlandapts.com/|MTH Management
Parkside Apartments|1224 E Saginaw St|{MT}|MTH Management
Walden Woods|2345 N Harrison Rd|https://liveatwaldenwoods.com/|MTH Management
NOCA Lofts|16820 Chandler Rd|https://www.nocalofts.com/|MTH Management
The Cottages at NOCA|3945 Hunsaker Dr|https://www.nocalofts.com/|MTH Management
3106 Holiday Apartments|3106 Holiday Dr|{MT}|MTH Management
Brentwood Apartments|2936 Kenwick Cir|{MT}|MTH Management
Times Square Apartments|5177 Marsh Rd|{MT}|MTH Management
Beal Street Apartments|208 Beal St|{PH}beal-street-apts-208-beal-street/|Prime Housing Group
Stoddard Apartments|134 Stoddard Ave|{PH}stoddard-apts-134-144-stoddard-ave/|Prime Housing Group
Cedarbrook Apartments|208 Cedar St|{PH}cedarbrook-apts-208-cedar-street/|Prime Housing Group
Lowebrook Apartments|1300 E Grand River Ave|{PH}lowebrook-1300-east-grand-river-ave/|Prime Housing Group
Riverside East and West|1310 E Grand River Ave|{PH}riverside-1310-1320-east-grand-river-ave/|Prime Housing Group
Norwood Apartments|1328 E Grand River Ave|{PH}norwood-1328-1332-east-grand-river-ave/|Prime Housing Group
Cedarview West|1368 E Grand River Ave|{PH}cedarview-west-1368-east-grand-river-ave/|Prime Housing Group
Cedarview East|1376 E Grand River Ave|{PH}cedarview-east-1376-1412-east-grand-river-ave/|Prime Housing Group
711 Burcham|711 Burcham Dr|{CU}|Cuddeback Real Estate
125 Kenberry|125 Kenberry Dr|{CU}|Cuddeback Real Estate
Victory on Abbot|635 Abbot Rd|{VI}msu-student-apartments-abbot/|Victory East Lansing
Victory on Burcham|755 Burcham Dr|{VI}msu-off-campus-student-housing-burcham/|Victory East Lansing
Victory Studios|129 Burcham Dr|{VI}off-campus-student-housing-near-msu/|Victory East Lansing
The Tower|2900 Northwind Dr|{CF}the-tower/|Foundation (PeakMade)
The Gates|500 E Michigan Ave|{CF}the-gates/|Foundation (PeakMade)
The Manor|128 Collingwood Dr|{CF}the-manor/|Foundation (PeakMade)""".split('\n')]
ROWS += [['North Pointe Apartments','1230 Haslett Rd','https://www.livenorthpointeapartments.com/','DTN Management'],['Brookport Apartments','1308 Haslett Rd','https://www.brookportapartments.com/','DTN Management'],['Old Canton Apartments','1342 Old Canton Ln','https://www.oldcantonapartments.com/','DTN Management'],
  ['Albert Apartments','551 Albert Ave','https://www.livealbertapartments.com/','DTN Management'],['Castle Pointe Apartments','3075 Endenhall Way','https://www.castlepointeapartments.com/','own site'],
         ['Albert Place Condominiums','600 Albert Ave','','unit owners (Albert Place Condominium Assoc.)'],['220 MAC Condominiums','220 MAC Ave','','unit owners']]   # 36 and 38 unit parcels (class 407): no rental office known, held
# 2026-12-15 Reddit pass: students name these (reddit_verdicts.json); within 6 km; each has its own site or manager page
RD=[['Trappers Cove Apartments','3001 Trappers Cove Trl','https://www.trapperscoveapts.com/','own site'],['Knob Hill Apartments','2300 Knob Hill Dr','https://www.knobhillapartments.com/','DTN Management'],
  ['Tammany Hills Apartments','3120 Staten Ave','https://www.mulderapartments.com/tammany-hills','Mulder Management'],['BLVD West Apartments','3113 Forest Rd','http://www.blvdwestapartments.com/','own site'],
  ['The View on Collins','4540 Collins Rd','http://www.theviewoncollins.com/','own site'],['Motor Wheel Lofts','707 Prudden St','http://hinclive.com/motorwheel-lofts/','H Inc.'],['Prudden Place','620 May St','https://www.pruddenplace.com/','Gillespie Group'],
  ['Marketplace Apartments','313 N Cedar St','http://marketplacelansing.com/','Gillespie Group'],['Fountain Place Apartments','920 S Washington Ave','https://princetonmanagement.com/communities/fountain-place-apartments/','Princeton Management'],
  ['Peppertree Park Townhomes','1715 Peppertree Ln','https://www.bgcommunities.com/rental-communities/peppertree-park','Beneicke Group']]
# 2026-12-16 double check: Morleigh Inc.'s own property pages (two sister buildings the candidates had folded in, two new ones); Jack Larson = the separate K & D parcel at 1019
MO="https://www.morleighinc.com/properties-1/"
RD+=[['Kimberly House Apartments','1111 Kimberly Dr',MO+'kimberly-house-apartments','Morleigh Inc.'],['Jack Larson Apartments','1019 Kimberly Dr','','K & D Affiliates'],['Senate Place Apartments','2620 Senate Dr',MO+'senate-place-apartments','Morleigh Inc.'],['Senate Place II Apartments','2730 Senate Dr',MO+'senate-place-ii-apartments','Morleigh Inc.'],
  ['Mapletree Apartments','2500 E Saginaw St',MO+'mapletree-apartments','Morleigh Inc.'],['Chief Okemos Circle Apartments','1720 Chief Okemos Circle',MO+'chief-okemos-circle-apts.','Morleigh Inc.']]
ROWS += RD
for n,a in [('Apollo','236 N Harrison Rd'),('Beal','525 MAC Ave'),('Bower','127 Whitehills Dr'),('Bowie','711 W Grand River Ave'),('Ferency','146 Collingwood Dr'),('Hedrick','140 Collingwood Dr'),('Howland','415 MAC Ave'),('Miles Davis','152 Collingwood Dr'),('New Community','425 Ann St'),('Orion','501 MAC Ave'),('Phoenix','239 Oakhill Ave'),('Raft Hill','420 Evergreen Ave'),('Toad Lane','415 Ann St'),('Vesta','505 MAC Ave')]:
    ROWS.append([f'{n} Co-op',a,SC+n.lower().replace(' ','-')+'/','Spartan Housing Cooperative'])
CITY={'Fairway Lane Apartments':'Lansing','3106 Holiday Apartments':'Lansing','Brentwood Apartments':'Lansing','Times Square Apartments':'Okemos'}; CITY.update({r[0]:'Okemos' if r[0].startswith(('Knob','Chief')) else 'Lansing' for r in RD})
import itertools
pl=json.load(open(D/'cand_places.json'))+json.load(open(D/'cand_rcp.json')); c=campus('michigan_state')['center']; out=[]; miss=[]
G={}
for x in pl:
    a=x.get('address') or ''
    if x.get('lat') and a: G.setdefault(norm_addr(a.split(',')[0]),(x['lat'],x['lng']))
for n,a,u,m in ROWS:
    ci=CITY.get(n,'East Lansing'); k=norm_addr(a.replace('MAC','M A C')); pos=P.get((ci.upper(),k)) or P.get((ci.upper(),norm_addr(a)))
    how='county_parcel' if pos else None; pos=pos or G.get(norm_addr(a)) or G.get(k)
    if not pos:   # the manager's number is inside a joined parcel: nearest parcel on the same side of the street, within 12 numbers
        nu,st=a.split(' ',1); best=None
        for d in range(2,14,2):
            for q in (int(nu)-d,int(nu)+d):
                best=best or P.get((ci.upper(),norm_addr(f'{q} {st}')))
        if best: pos=best; how='neighbour_parcel'; print('neighbour parcel for',n)
    AT={'Trappers Cove Apartments':'3200 trappers cove trail','Tammany Hills Apartments':'3015 staten ave','The View on Collins':'4500 collins rd','Senate Place Apartments':'2740 senate dr'}   # the complex's own parcel stands under another number
    if not pos and n in AT: v=json.load(open(D/'cache/parcel_index.json'))[AT[n]][0]; pos=(v[2],v[3],v[4]); how='county_parcel'
    if not pos: miss.append((n,a)); continue
    out.append({'name':n,'address':f'{a}, {ci}, MI','lat':pos[0],'lng':pos[1],'type':'co_op' if 'Co-op' in n else 'condo' if 'Condominiums' in n else 'apartment','manager':m,'website':u,'url':u,'pin':how or 'lead pin','parcel_class':pos[2] if len(pos)>2 else None,'dist_m':round(haversine_m(c[0],c[1],pos[0],pos[1])),'sources':['manager_list:'+m]})
(D/'cand_manual.json').write_text(json.dumps(out,indent=1)); print(len(ROWS),len(out),'no pin:',miss); print([(o['name'],o['pin']) for o in out if o['pin']!='county_parcel'],[(o['name'],o['parcel_class']) for o in out if o['parcel_class'] not in (201,202,None)])
