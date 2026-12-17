import json
S=r'(?:right now|Available now|, \d{4}|Floor plans at [\w ]{0,50}?(?:Apartments|The Trails))\s+(?P<name>[^·$]{2,28}?) (?P<beds>Studio|\d) ?(?:Bedrooms?)? · (?P<baths>[\d.]+) Baths? · (?P<sqft>[\d,]+)(?:-[\d,]+)? sq ft · '
summ=lambda n:{'name':n,'backend':'text_rows','params':{'fetch':'http','patterns':[{'pattern':S+r'(?:Starting at )?\$(?P<price>[\d,]+)/month · (?=Available)'},{'pattern':S+r'(?:Starting at )?\$(?P<price>[\d,]+)/month · (?=No units)','note':'no units available right now'},{'pattern':S+r'(?=No units)','note':'no units available right now'}]}}
P=[dict(summ('The Ridge on 34th Avenue Apartments'),url='https://ridgeon34th.com/floorplans'),dict(summ('Gardenview Apartments'),url='https://gardenviewapthomes.com/floorplans'),dict(summ('The Trails'),url='https://thetrailsapartmentsgainesville.com/floorplans'),
 {'name':'Hamlet Cove Apartments','backend':'text_rows','url':'https://hamletcoveapartments.com/','params':{'fetch':'render','patterns':[{'pattern':r'(?P<beds>\d) Bedrooms?, (?P<baths>\d) Bathrooms?.{0,160}?(?P<sqft>\d{3,4}) sq ft.{0,200}?CLASSIC UNITS: Rent today – \$(?P<price>[\d,]+)','label':'{beds} Bed {baths} Bath - Classic'},{'pattern':r'(?P<beds>\d) Bedrooms?, (?P<baths>\d) Bathrooms?.{0,160}?(?P<sqft>\d{3,4}) sq ft.{0,200}?CLASSIC UNITS.{0,160}?Rent today – \$[\d,]+ UPDATED UNITS.{0,140}?Rent today – \$(?P<price>[\d,]+)','label':'{beds} Bed {baths} Bath - Updated'}]}},
 {'name':'The Collective at Archer','backend':'text_rows','url':'','params':{'fetch':'render','patterns':[{'pattern':r'Floor Plan\) (?P<name>[\w ]{3,28}?) Beds (?P<beds>\d|Studio) Baths (?P<baths>[\d.]+) Size (?P<sqft>[\d,]+) sq ft Starting at (?:\$(?P<price>[\d,]+)/mo|Call)'}]}},
 {'name':'City Place at Celebration Pointe Apartments','backend':'text_rows','url':'','params':{'fetch':'render','patterns':[{'pattern':r'(?P<name>[A-Z]\w+) (?P<beds>\d) beds? (?P<baths>[\d.]+) baths? (?P<sqft>[\d,]+) sq\. ft\. Starting at \$(?P<price>[\d,]+)'}]}}]
def U(s,k): return json.load(open(f'raw/{s}/meta.json'))['pages'][k]
for p,s,k in ((0,'the-ridge-on-34th-avenue-apartments','floorplans'),(1,'gardenview-apartments','floorplans'),(2,'the-trails','floorplans'),(3,'hamlet-cove-apartments','floorplans'),(4,'the-collective-at-archer','floorplans'),(5,'city-place-at-celebration-pointe-apartments','floorplans')): P[p]['url']=U(s,k)
G=lambda n,u:{'name':n,'backend':'g5_sniff','url':u,'params':{}}
for n,s in (('Aqua at Windmeadows','aqua-at-windmeadows'),('Treehouse Village Condominiums','treehouse-village-condominiums'),("Hunter's Run Apartments",'hunter-s-run-apartments'),('Reserve At Kanapaha','reserve-at-kanapaha')):
    try: P.append(G(n,U(s,'floorplans')))
    except KeyError: print('no floorplans page',n)
P+=[{'name':'Upper Westside','backend':'rentcafe_fp_detail','url':'https://upperwestsideuf.securecafe.com/onlineleasing/upper-westside-apartments/floorplans.aspx','params':{}},
 {'name':'Towne Parc Apartments','backend':'rentcafe_fp_detail','url':'https://towneparc.securecafe.com/onlineleasing/towne-parc-apartments/floorplans.aspx','params':{}},
 {'name':'The Galen Apartments','backend':'appfolio_units','url':'https://aligncommunities.appfolio.com/listings','params':{'address_match':['1626 SW 14th St','1626 SW 14th Street'],'split_listings':True}},
 {'name':'The Seaboard Apartments','backend':'appfolio_units','url':'https://aligncommunities.appfolio.com/listings','params':{'address_match':['478 SE 9th St','478 SE 9th Street','478 SE 9 St'],'split_listings':True}}]
json.dump(P,open('cand_own.json','w'),indent=1)
P=[p for p in P if p['backend'] not in('g5_sniff','rentcafe_fp_detail')]
E1=lambda n,u:{'name':n,'backend':'entrata_pp','url':u,'params':{}}
P+=[E1('Hideaway Gainesville','https://entratasnipit.hideawaygainesville.com/Apartments/module/student_property_info/property%5Bid%5D/1166616/student/'),E1('The Row on 3rd','https://entrata.therowuf.com/Apartments/module/student_property_info/property%5Bid%5D/100171541/student/'),E1('The Row','https://entrata.therowgainesville.net/gainesville/the-row/student/')]
for n,r in (('The Row on 5th','^R5-'),('The Row on 7th','^R7-')): P.append({'name':n,'backend':'filtered_source','url':'https://entrata.therowuf.net/gainesville/the-row-on-5th-7th/student/','params':{'backend':'entrata_pp','label_match':r}})
for n,u,l in (('Aqua at Windmeadows','https://goaquaapartments.com/','g5-cl-1o9zp51ohq-goldoller-management-services-llc-gainesville-fl'),("Hunter's Run Apartments",'https://huntersrungainesville.com/','g5-cl-1qf6a4bs6a-royal-american-management-gainesville-fl'),('Reserve At Kanapaha','https://thereserveatkanapaha.com/','g5-cl-1qf6a45cow-royal-american-management-gainesville-fl')): P.append({'name':n,'backend':'g5_graphql_floorplans','url':u,'params':{'location_urn':l}})
json.dump(P,open('cand_own.json','w'),indent=1)

HP=r'\(img: (?P<name>[^)]{2,40})\) .{0,110}?(?P<beds>Studio|\d Bed)(?:room)?s?,? (?P<baths>[\d.]+) Baths? (?P<sqft>[\d,]+) SF (?:Starting at \$(?P<price>[\d,]+)|Call for)'
for n,u in (('Hub University','https://huboncampus.com/gainesville-university/floor-plans/'),('Hub 3rd Ave.','https://huboncampus.com/gainesville-third-ave/floor-plans/')): P.append({'name':n,'backend':'text_rows','url':u,'params':{'fetch':'render','patterns':[{'pattern':HP},{'pattern':HP.replace(r'(?P<beds>Studio|\d Bed)','Murphy'),'beds':'0','note':'studio with a Murphy bed'}]}})
json.dump(P,open('cand_own.json','w'),indent=1)
