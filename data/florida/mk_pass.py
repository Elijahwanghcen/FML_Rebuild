import json
U={x['name']:x for x in json.load(open('unpriced_pass.json'))}
UF='https://housing.ufl.edu/rates-payments-agreements/graduate-and-family-housing-rental-rates/'
P=[]
def t(n,u,pats,fetch='http',note='',cfg='',**k): P.append({'name':n,'backend':'text_rows','url':u,'params':dict({'fetch':fetch,'patterns':pats},**({'note':note} if note else {}),**k),'note':cfg})
for n,a,z in (('Corry Village','Corry Village 1 Bedroom','Diamond Village'),('Diamond Village','Diamond Village 1 Bedroom','Tanglewood'),('Tanglewood Village','Tanglewood Apartments Efficiency','2026 - 2027')):
    t(n,UF,[{'pattern':r'(?P<name>(?P<beds>\d) Bedroom (?:Apartment|Townhouse)) \$(?P<price>[\d,]+)'},{'pattern':r'(?P<name>Efficiency Apartment) \$(?P<price>[\d,]+)','beds':'0'}],note='university rate 7/1/27-6/30/28, whole apartment',section=[a,z],basis_unit_match='.')
P[0]['params']['section'][0]=P[0]['params']['section'][0]
CM=r'Floor plan diagram for (?P<name>%s[^,)]*), (?P<beds>studio|\d)[^)]{0,40}\).{0,90}?Rent \$ ?(?P<price>[\d,]+) ?/mo Size (?P<sqft>[\d,]+) sq ft Layout (?:\d Bed|Studio) / (?P<baths>[\d.]+) Bath'
for n,k in (('Parkside Apartments','Parkside'),('College View','College View')): t(n,'https://floorplans.collegemanor.org/',[{'pattern':CM%k}],'render',basis_unit_match='.')
for n in('Lyons Corner','Anthem House','RISE 34th'):
    for be in('entrata_pp','entrata_fp_cards'): P.append({'name':n,'backend':be,'url':U[n]['url'],'params':{'basis_unit_match':'whole unit|entire'}})
t('Upper Westside',U['Upper Westside']['url'],[{'pattern':r'(?P<beds>\d|Studio) ?(?:Beds?)? \| (?P<baths>[\d.]+) Baths? \| (?P<sqft>[\d,]+) sq ft Starting At \$(?P<price>[\d,]+)/mo','label':'{beds} Bed {baths} Bath - {sqft} sq ft'}],'render')
t('Palm Bay Apartments',U['Palm Bay Apartments']['url'],[{'pattern':r'(?P<beds>\d)B(?P<baths>\d)B -- \$(?P<price>[\d,]+)/M','label':'{beds} Bed {baths} Bath'}])
t('Villa Ravine Apartments',U['Villa Ravine Apartments']['url'],[{'pattern':r'(?P<name>(?:(?P<beds>\d) Bedroom|Studio|Efficiency)[\w ]{0,24}?) \$(?P<price>[\d,]+)/mo\. (?P<sqft>[\d,]+) sq\. ft\. (?:\d Bedrooms? )?(?P<baths>[\d.]+) Bath'}])
PW=r'(?P<beds>ONE|TWO|THREE|\d) BEDROOMS? / (?P<baths>ONE|TWO|\d) BATHROOMS? RENT: \$(?P<price>[\d,]+)\.00.{0,90}?SQUARE FOOTAGE: (?P<sqft>[\d,]+)'
for n in('Pinewood I','Pinewood Terrace','Millhopper Pines'): t(n,U[n]['url'],[{'pattern':PW,'label':'{beds} bedroom'}])
t('The Galen Apartments',U['The Galen Apartments']['url'],[{'pattern':r'\$(?P<price>[\d,]+) – \$(?P<price_hi>[\d,]+) /mo (?P<name>(?:\w+ )?(?P<beds>\d) Bedroom)','price_basis':'advertised_range'}],'render')
P.append({'name':'Metro 39 Apartments','backend':'appfolio_units','url':'https://union.appfolio.com/listings','params':{'address_match':['4120 NW 37th Place','4120 NW 37th Pl'],'split_listings':True},'source_type':'manager_portal'})
json.dump(P,open('cand_pass.json','w'),indent=1)
P=[p for p in P if not(p['name'] in('Lyons Corner','Anthem House','RISE 34th') and p['backend']=='entrata_fp_cards')]
for p in P:
    if p['name']=='Pinewood Terrace': p['params']['urls']=['https://www.pinewoodprop.com/%s-pinewood-terrace'%x for x in('1-bedroom-1-bathroom','2-bedrooms-2-bathrooms','3-bedrooms-2-bathrooms')]
    if p['name']=='Upper Westside': p['params']['basis_unit_match']='.'; p['note']='1BR $1,6xx to $1,7xx against 2BR $2,275: whole apartment'
t('Pinewood II','https://www.pinewoodprop.com/home/pinewood-ii',[{'pattern':PW.replace('BEDROOMS?','BEDROOMS?').replace('(?P<baths>ONE|TWO|\\d)','(?P<baths>ONE AND HALF|ONE|TWO|\\d)'),'label':'{beds} bedroom'}],urls=['https://www.pinewoodprop.com/1-bedroom-1-bathroom-pw2','https://www.pinewoodprop.com/2-bedrooms-15-bathrooms'])
BL='{beds} Bed {baths} Bath'
t('Country Village','https://www.bantaproperties.com/Country_Village',[{'pattern':r'(?P<beds>\d) Bed / (?P<baths>[\d.]+) Bath Size:? \((?P<sqft>[\d,]+) sq','label':BL}],note='call for pricing')
t('Southwood','https://www.bantaproperties.com/Southwood',[{'pattern':r'(?P<beds>\d) Bed / (?P<baths>[\d.]+) Bath (?P<name>Townhouse )?Size: \(?(?P<sqft>[\d,]+) sq','label':BL+' {name}'}],note='call for pricing')
t('Madison on 20th Apartments','https://madisonon20th.com/',[{'pattern':r'(?i)(?P<beds>\d) ?(?:bed(?:room)?|br)\b.{0,25}?(?P<baths>\d) ?ba\w*.{0,12}?(?P<sqft>\d{3,4}) ?(?:sq|sf)','label':BL}],note='call for pricing')
t('Roberts Stadium Club','https://stadiumclubuf.com/residential/',[{'pattern':r'(?P<sqft>[\d,]+) SQUARE FEET (?P<beds>\d) BEDROOMS? (?P<baths>[\d.]+) BATHROOMS?','label':BL+' - {sqft} sq ft'}],note='contact to lease')
P.append({'name':'Midtown Apartments','backend':'entrata_pp','url':U['Midtown Apartments']['url'],'params':{}})
t('Bellamay Grand Apartments','https://bellamaygrand.com/floorplans.html',[{'pattern':r'(?P<name>(?P<beds>\d) Bedroom(?: with Den)?)(?: Apartments?)?','label':'{name}'}],note='call for pricing')
json.dump(P,open('cand_pass.json','w'),indent=1)
W={'Pinewood Terrace','Pinewood II','Country Village','Southwood','Madison on 20th Apartments','Roberts Stadium Club','Midtown Apartments','Bellamay Grand Apartments'}
L={'Country Village','Southwood','Madison on 20th Apartments','Roberts Stadium Club','Midtown Apartments','Bellamay Grand Apartments'}
for p in P:
    if p['name'] in L: p['keep']=True
json.dump(P,open('cand_pass.json','w'),indent=1); json.dump([p for p in P if p['name'] in W],open('cand_pass2.json','w'),indent=1)
