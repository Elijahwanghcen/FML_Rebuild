"""Hand decisions for florida, 2026-12-15. Writes resolutions.json and building_types.json."""
import json
R=[]
def keep(o,c=None,why='',**k): R.append(dict(original_name=o,status='KEEP',reason=why,**({'canonical_name':c} if c else {}),**k))
def al(o,t,why): R.append(dict(original_name=o,status='ALIAS_TO',alias_to=t,reason=why))
def rej(why,*o):
    for x in o: R.append(dict(original_name=x,status='REJECT_PROPERTY_ROW',reason=why))
def add(c,a,lat,lng,why,w=None,al_=(),t='apartment',**k): R.append(dict(original_name=c,canonical_name=c,status='ADD',property_address=a,lat=lat,lng=lng,reason=why,website_url=w,aliases_add=list(al_),building_type=t,miss_cause='missing_from_merge',**k))
G=', Gainesville, FL '
# --- renames ---
keep('College Park Midtown','College Park at Midtown','collegeparkatmidtown.com; 303 NW 17th St leasing office')
keep('Theory Gainesville',None,'Google and the UF directory both give 1210 NW 5th Ave; roster had NW 5th Street',property_address='1210 NW 5th Ave'+G+'32601')
keep('The Standard Private Room','The Standard at Gainesville','directory ad title; 1360 W University Ave = thestandardgainesville.landmark-properties.com')
keep('Highbranch 3x3 Sublet','Highbranch Gainesville','UF directory lists Highbranch at 1007 SW 16th Ave and "The Retreat" at the same community; yugo.com',aliases_add=['The Retreat','The Retreat at Gainesville','Yugo Highbranch'],property_address='1007 SW 16th Ave'+G+'32601')
keep('Sublease - Midtown Apartments','Midtown Apartments','directory ad title; livemidtownapts.com')
keep('Sweetwater Gainesville Apartments, Very Close to Campus','Sweetwater Gainesville','directory ad title; sweetwatergainesville.com, 1225 W University Ave')
keep('Campus View South - by Sorority Row','Campus View South Condominiums','separate condo, 1185 SW 9th Rd, 93 units on the parcel record')
keep('The Palms','The Palms Condominiums','230 SW 2nd Ave',aliases_add=['Gainesville Palms','The Palms'])
keep('University Heights, One Bedroom Apartment Near Campus','Haven at University Heights','1100 SW 8th Ave, 40 units; Trimark sold it, now a Haven building',website_url='https://havenatuniversityheights.prospectportal.com/',manager='Hackberry Lane (Haven)',aliases_add=['University Heights'])
keep('Ashton lane phase 2','Old Row at Ashton Lane','Trimark sold it; new portal prints 1008 SW 5th Ave',aliases_add=['Ashton Lane','Ashton Lane Luxury Apartments','Ashton Lane Phase 2'],website_url='https://oldrowashtonlane.prospectportal.com/',manager='Hackberry Lane (Old Row)',property_address='1008 SW 5th Ave'+G+'32601')
T='https://www.trimarkproperties.com/gainesville/'
SOLD='Trimark sold its student housing portfolio (notice on trimarkproperties.com, read 2026-12-15); '
OR='Hackberry Lane (Old Row)'
for o,c,u,al_,ad in [
 ('Estates at Sorority Row Luxury Apartments','Estates at Old Row','https://estatesatoldrow.prospectportal.com/',['Estates at Sorority Row'],'825 SW 11th St'),
 ('Royale Palms Luxury Apartments','Old Row at Royale Palms','https://oldrowroyalepalms.prospectportal.com/',['Royale Palms'],'1015 SW 7th Ave'),
 ('Archstone Luxury Apartments','Old Row at Archstone','https://oldrowatarchstone.prospectportal.com/',['Archstone'],'1116 SW 1st Ave'),
 ('Stratford Court Luxury Apartments','Old Row at Stratford Court','https://oldrowatstratfordcourt.prospectportal.com/',['Stratford Court'],'1007 SW 6th Ave'),
 ("Deco '39 Luxury Apartments",'Old Row at Deco 39','https://oldrowdeco39.prospectportal.com/',["Deco '39",'Deco 39'],'320 SW 10th St'),
 ('Heritage Oaks Luxury Apartments','Old Row at Heritage Oaks','https://oldrowheritageoaks.prospectportal.com/',['Heritage Oaks'],'110 NW 12th Terrace'),
 ('Greystone Luxury Apartments','Old Row at Greystone','https://oldrowgreystone.prospectportal.com/',['Greystone'],'909 SW 6th Ave'),
 ('Tuscana Luxury Apartments','Old Row at Tuscana','https://oldrowtuscana.prospectportal.com/',['Tuscana'],'811 SW 8th St'),
 ('Union Street Apartments','Old Row on Union Street','https://oldrowunionstreet.prospectportal.com/',['Union Street Historic Apartments','Union Street Apartments'],'1202 SW 1st Ave'),
 ('Latitude 29°','Old Row at Latitude 29','https://oldrowlatitude29.prospectportal.com/',['Latitude 29'],'1016 SW 8th Ave'),
 ('Sabal Palms','Old Row at Sabal Palms','https://oldrowsabalpalms.prospectportal.com/',['Sabal Palms'],'1013 SW 7th Ave')]:
    keep(o,c,SOLD+'same address on the new portal, linked from hackberrylane.com/old-row',website_url=u,manager=OR,aliases_add=al_,property_address=ad+G+('32603' if 'NW' in ad else '32601'))
for o,c,u,al_ in [('Cascades Luxury Apartments','Haven at Cascades','https://havenatcascades.prospectportal.com/',['Cascades','Cascades Luxury Apartments']),('Savion Park Luxury Apartments','Haven at Savion Park','https://havenatsavionpark.prospectportal.com/',['Savion Park']),('Camden Court Luxury Apartments','Haven at Camden Court','https://havencamdencourt.prospectportal.com/',['Camden Court']),('Arbor Lofts','Haven at Arbor Lofts','https://havenarborlofts.prospectportal.com/',['Arbor Lofts'])]:
    keep(o,c,SOLD+'now a Haven building, linked from hackberrylane.com/locations',website_url=u,manager='Hackberry Lane (Haven)',aliases_add=al_)
add('Old Row at Solaria','1024 SW 7th Ave'+G+'32601',29.645222,-82.337063,SOLD+'new portal','https://oldrowsolaria.prospectportal.com/',['Solaria','Solaria Luxury Apartments','Solaria North'],'student_housing',manager=OR)
keep('Old Row at Rosemary','Old Row at Rosemary Square','own site prints 711 NW 10th St',website_url='https://www.oldrowatrosemarysquare.com/',aliases_add=['Rosemary Square'],manager=OR)
keep('Old Row','Old Row on 12th','own site prints 304 SW 12th St, four priced plans',website_url='https://www.oldrowon12th.com/',manager=OR)
keep('Old Row at Ivy House',None,'own site prints 1005 SW 8th Ave; formerly the Trimark Ivy House',aliases_add=['Ivy House'],manager=OR)
add("Old Row at Freddie's Garden",'636 NW 10th St'+G+'32601',None,None,'own site, 3BR cottages','https://www.oldrowatfreddiesgarden.com/',["Freddie's Garden"],'student_housing',manager=OR)
add("Old Row at Carver's Corner",'1211 NW 7th Ave'+G+'32601',None,None,'own site, student houses','https://www.oldrowatcarverscorner.com/',["Carver's Corner"],'student_housing',manager=OR)
add("Old Row at Ansley's Way",'1326 NW 5th Ave'+G+'32603',None,None,'own site, student townhomes; not Ansley Terrace (110 NW 9th Ter, still Alligator Realty)','https://www.oldrowatansleysway.com/',["Ansley's Way"],'student_housing',manager=OR)
add('Old Row at Eastwood','1111 NW 6th Pl'+G+'32601',None,None,'own site: eight houses on NW 6th Ave, NW 6th Pl, NW 7th Ave and SW 7th Ave; pin on the NW cluster','https://www.oldrowateastwood.com/',['Eastwood'],'student_housing',manager=OR)
keep('Gertner Apartments',None,'1103 SW 4th Ave and 1008 SW 5th Ave, 13 units on the parcel record')
keep('The Row on 3rd',None,'therowuf.com/the-row-on-3rd/; 61 units, owner THE ROW ON 3RD LLC',website_url='https://therowuf.com/the-row-on-3rd/',aliases_add=['Lyncourt Square'])
keep('Looking Glass Apartments - Stadium Central','Stadium Central','Circa Properties building page, 105 NW 19th St',website_url='https://circaproperties.com/stadium-central/',property_address='105 NW 19th St'+G+'32603')
keep('The Craftsman','The Craftsman','Circa luxury townhomes; Google 405 NW 19th St',website_url='https://circaproperties.com/the-craftsman-luxury-townhomes/',property_address='405 NW 19th St'+G+'32603',aliases_remove=['Houses Near UF'])
keep('Cooperative Living','Cooperative Living Organization','student co-op, 117 NW 15th St, land held by the state; cloliving.org',website_url='https://cloliving.org/',aliases_add=['CLO','Collegiate Living Organization'])
keep('Zaya','Zaya Gainesville','zayagainesville.com: building at 3552 SW 20th Ave, leasing office 1404 W University Ave, opens Fall 2027',website_url='https://zayagainesville.com/',property_address='3552 SW 20th Ave'+G+'32607',leasing_office_address='1404 W University Ave Ste 60'+G+'32603')
keep('Hammocks off Newberry','The Hammocks Off Newberry','hammocksoffnewberry.com; formerly Hampton Forest',website_url='https://www.hammocksoffnewberry.com/',aliases_add=['Hampton Forest'])
keep('Hammocks at Camelot',None,'328 SW 34th St; formerly Village 34',website_url='https://www.hammocksatcamelot.com/',aliases_add=['Village 34'])
keep('Arbors at Tumblin Creek','Arbours at Tumblin Creek','own site spells it Arbours')
keep('Redpoint Gainesville',None,'5120 SW 13th Pl; formerly The Woodlands')
keep('MAA','MAA Steeplegate','1105 Fort Clarke Blvd; formerly The Paddock Club',aliases_add=['Steeplegate','The Paddock Club'],aliases_remove=['MAA'])
keep('Skyglass Apartments',None,'2306 SW 13th St, 116 units; formerly Lakeshore Towers')
keep('Parkside II Apartments','Parkside Apartments','Collier; 951 SW 11th St (28) and 1020 SW Depot Ave (12)',aliases_add=['Parkside I','Parkside II'])
keep('Seagle Building',None,'408 W University Ave; residential condos above the offices (17 on the parcel record)',aliases_remove=['Office Space for Lease'])
keep('Bivens Cove',None,'3301 SW 13th St; row had been merged with Tivoli',website_url='https://www.bivenscove.com/')
add('Tivoli Apartments','2841 SW 13th St'+G+'32608',29.6243,-82.3389,'tivoligainesville.com; split from Bivens Cove','https://www.tivoligainesville.com/',['Tivoli Apartments in Gainesville','Tivoli Gainesville'])
add('Kensington South Condominiums','3901 SW 20th Ave'+G+'32607',29.633568,-82.381695,'separate condo phase; split from Kensington North',None,['Kensington South'],'condo')
add('Campus View North Condominiums','1142 SW 9th Rd'+G+'32601',29.64289,-82.337421,'32 units on the parcel record',None,['Campus View North'],'condo')
add('Tumblin Creek Condominiums','1015 SW 9th St'+G+'32601',29.642874,-82.332482,'64 units on the parcel record',None,['Tumblin Creek'],'condo')
add('Oakbrook Condominiums','1208 SW 16th Ave'+G+'32601',29.637142,-82.337933,'132 units on the parcel record; not Oakbrook Walk',None,['Oakbrook'],'condo')
add('Pickwick Park Condominiums','4411 SW 34th St'+G+'32608',29.612710,-82.370884,'112 units on the parcel record',None,['Pickwick Park'],'condo')
add('Regents Park Condominiums','335 NE 2nd Ave'+G+'32601',29.6533265,-82.3223684,'52 units on the parcel record',None,['Regents Park'],'condo')
add('Lofts at West University Condominiums','20 SW 6th St'+G+'32601',29.651430,-82.331102,'54 units on the parcel record; a unit is in the UF directory',None,['Lofts at W University Ave','Lofts at West University'],'condo')
add('Bivens Forest Condominiums','1430 SW 25th Pl'+G+'32608',29.629080,-82.340953,'about 50 units by Bivens Arm; goldenrule HOA list',None,['Bivens Forest'],'condo')
add('Bivens Lake Estates North Condominiums','2554 SW 14th Dr'+G+'32608',29.627393,-82.341431,'87 units on the parcel record',None,['Bivens Lake Estates North'],'condo')
add('Sweetwater on 16th','205 SE 16th Ave'+G+'32601',29.6286764,-82.3245018,'Google listing with 206 ratings dropped by the merge','http://www.sweetwateron16th.net/',['Aviara','In The Pines Apartments'])
add('The Katherine Apartments','4203 NE 2nd Way'+G+'32609',29.69217,-82.324519,'same owner family as The Wilbury and The Elizabeth','https://thekatherine.apartments/',['Pine Forest Homes'])
keep('Bivens Lake Estates South Condominiums',None,'147 units on the parcel record',property_address='2720 SW 14th Dr'+G+'32608')
keep('Brandywine Apartments','Brandywine Condominiums','2811 SW Archer Rd',property_address='2811 SW Archer Rd'+G+'32608')
keep('Brickhouse Villas','Brick House Villas','UF directory, 1024-1026 SW 1st Ave, 12 units',property_address='1026 SW 1st Ave'+G+'32601')
keep('Madison Cove',None,'5500 SW Archer Rd')
keep('Avanath Fairmont Oaks','Fairmont Oaks','316 SW 62nd Blvd; Avanath is the former owner, alias Savannah Place')
keep('Linton Oaks',None,'1005 SW 60th Ter, about 34 units; website in Google now serves gambling spam, so it is cleared',website_url=None)
keep('Oasis Apartments','The Oasis Apartments','3436 SW 42nd Ave, 28 units; Google website redirects to an Arizona property, cleared',website_url=None)
keep('Holly Heights Apartments','Holly Heights','SW 67th-70th Ter fourplexes run as one community (UF directory "2252 - Holly Heights")')
keep('Dream Gainesville',None,'own site, priced plans, 2-4BR rental homes',website_url='https://dreamgainesville.com/')
keep('MADISON MANOR APARTMENTS','Madison Manor Apartments','case')
keep('Magnolia Place','Magnolia Place Townhomes','5075 NW 43rd Ave')
keep('The Social at Midtown',None,'1728 W University Ave; Google website points at Cabana Beach',website_url=None) if False else None
keep('Robinson\'s Manor Apartments','Robinsons Manor','own site spelling')
keep('Hawthorne Reserve Apartments','Hawthorne Reserve Condominiums','186 units on the parcel record')
keep('Concordia Condos Apartments','Concordia Condominiums','68 units on the parcel record')
keep('UFORA Gainesville','Ufora Gainesville','liveufora.com')
keep('The Viceroy - College Park at Midtown',None,'College Park building at 310 NW 15th St')
keep('The Heights - College Park','The Heights - College Park at Midtown','College Park building at 1880 NW 3rd Ave')
rej('55+ housing by its own site (Elijah, 2026-12-15)','Millhopper Pines')
rej('income-restricted housing by its own site (Elijah, 2026-12-15)','Harbor Cove','Harbor Cove Apartments','Residences at Oakview')
keep('Legacy at The Standard',None,'own site and county parcel print 1305 NW 5th Ave, owner LEGACY AT THE STANDARD LLC; Google says 1309 NW 4th Pl (Elijah, 2026-12-15)',property_address='1305 NW 5th Ave, Gainesville, FL 32603')
al('Liv+ Gainesville','Alsander GNV','parcel owner of 1900 SW 13th St is MCI-LIV INVESTORS LLC; the old livplusgainesville.com domain now serves gambling spam')
keep('Prairiewood condominium','Prairiewood Condominiums','82 units on the parcel record, 2490 SW 14th Dr')
C='source check 2026-12-15: own site, address matches'
for o,u in [('University Commons','https://universitycommonsuf.com/'),('The Quarters','https://www.thequartersgainesville.com/'),('The Hammocks off 6th','https://hammocksoff6th.com/'),('The Hammocks by Butler','https://hammocksbybutler.com/'),('Evergreen Westside','https://www.evergreenwestsideapartments.com/'),('The Collective at Archer','https://www.thecollectiveatarcher.com/'),('Noble on Newberry','https://nobleonnewberry.com/'),('The Carson Apartments','https://www.thecarson.apartments/')]: keep(o,None,C,website_url=u)
add('Park Lane','5900 SW 76th Ct'+G+'32608',None,None,C,'http://www.parklaneapts.com/')
add('Eagle Point Villas','9003 NW 18th Pl'+G+'32606',None,None,C+'; Contemporary Management Concepts','https://www.eaglepointvillas.com/',manager='Contemporary Management Concepts')
add('88th Street Cottages','7058 SW 88th St'+G+'32608',None,None,C+'; Contemporary Management Concepts','https://www.88thstreetcottages.com/',manager='Contemporary Management Concepts')
add('Santa Fe Trace','3310 NW 91st St'+G+'32606',None,None,C,'https://www.santafetrace.com/')
rej('subsidized, income-restricted or supervised housing','Majestic Oaks Apartments')
rej('mobile home park','Oak Park Village')
# --- same building listed twice ---
D='directory or Google duplicate of the same address'
for o,t in [('Summer 2027 UF Hub on 3rd Relet Private Room + Bathroom Near','Hub 3rd Ave.'),('Lark Gainesville 4x4','Lark Gainesville'),('Wildflower Appartments','Wildflower'),('Steps from Shands. Ready for Rotations. Medical Students.','Summit House Condominiums'),('The Continuum - Studio Relet','The Continuum'),('Centro Luxury Apartments, Apartment Close to Campus, Good Qu','Centro'),('The Quad Luxury Studio, built in 2019, two blocks from campu','The Quad'),('Spring + Summer Sublease Greystone Available Now Near UF – F','Old Row at Greystone'),('Monarch (close to campus)','Monarch Gainesville'),('Rithu Apartment','Monarch Gainesville'),('Cottage Grove at Gainesville 3x3 Sublet 😊','Cottage Grove at Gainesville'),('Lyons Corner Townhomes','Lyons Corner'),('Residences at Magnolia St','Magnolia Street Residences'),('Treehouse Villages, 81 SE 16th Avenue,','Treehouse Village Condominiums'),('Newly remodeled apartment, close to campus, Campus Edge','Campus Edge Condominiums'),('University Club Apartments','University Club'),('Y-227 2811 S.W. Archer Rd.','Brandywine Condominiums'),('Brandywine','Brandywine Condominiums'),('Nice two bed one bath condo with private yard close to UF/Sh','Gator Place Condominiums'),('The Enclave 3x3 Lease Takeover','The Enclave'),('The Enclave Apartments, Building N','The Enclave'),('Campus Circle','Campus Circle Gainesville'),('The Ridge Spring Sublease, Private Room + Bath in 4x4 Townho','The Ridge'),('Hideaway','Hideaway Gainesville'),('The Quarters Gainesville','The Quarters'),('Redpoint Private Room & Bath Available. Move in Anytime','Redpoint Gainesville'),('Cabana Beach 4x4 Premium - Private Bedroom Lease Takeover, F','Cabana Beach'),('Lux13 Apartments','LUX13'),('Bivens Cove Apartments','Bivens Cove'),('Highbranch Gainesville','Highbranch Gainesville'),('Yugo Highbranch','Highbranch Gainesville'),('Village Park Apartments','Highbranch Gainesville'),('Cascades Apt - full','Haven at Cascades'),('The Polos','The Polos of Gainesville'),('The Polos Apartments','The Polos of Gainesville'),('Countryside at the University','Countryside at the University Condominiums'),('Forest View Apartments','Forest View'),('Will’s Place','Uptown Village Apartments'),('Whispering Pines','Cypress Villas'),('Stoneridge Apartments Building A','Stoneridge Apartments'),('Lexington Crossing Apartments Phase 2','Lexington Crossing'),('Holly Heights North','Holly Heights'),('Residences Market West','Residences at Markets West'),('Reflections Apartments','Reflections'),('Kensington Park','Kensington North Condominiums'),('1595 NW 29TH RD','Eagle Trace Townhomes'),('1852 NW 34th Street','Greenbriar Terrace Condominiums')]:
    if o!=t: al(o,t,D)
# --- rejects ---
rej('university residence hall, dining or office; not a rental','University of Florida: Beaty Towers','UF Housing and Residence Life','Honors Village','University of Florida: Keys Residential Complex','University of Florida: Springs Residential Complex','J. Wayne Reitz Union','Murphree Commons Building','University of Florida: Lakeside Complex',"Juanita's Dorm",'Mack Tyner Scholarship House')
rej("a manager's or locator's office, not a building",'Swamp Rentals','Apartments Near UF','The Collier Companies','AMJ Group office (502 NW 16th Ave)','NextHome South Pointe - Gainesville','SwampStays','10 Reasons to Hire a Professional Property Manager')
rej('commercial, government or blog row','City of Gainesville','Butler Center ::: Building a Capsule Wardrobe for Effortless','Celebration Pointe Announces Second Building of Class-A Offi','Oaks Square','Scottrade','Office of Equal Opport','Millhopper Square','Tower Center','Markets West at Tower Road','4881 Condo Association','Wellerson Apartments','Oak - Gainesville','The Social at Midtown')
rej('for sale, not for rent','Archer Place Condominiums')
rej('senior, assisted or 55+ housing','Choreograph Gainesville','Trustwell Living at Hunters Crossing Place','Oak Hammock','Atrium at Gainesville','Pine Grove Apartments','The 400 Apartments','Harpers Pointe')
rej('subsidized, income-restricted or supervised housing','Satellite Apartments','Carver Gardens Apartments','Gardenia Garden Apartments','Village Crossing Apartments','Choice Apartments','Meridian Supervised Apartments',"Jessie's Village",'Banyan Hammock Apartments','Royal Park Apartments','Grove at Sweetwater Preserve','Sunshine Apartments','Pine Meadow Apartments','4 Lux Kings Independent Living (non-medical)','Sunrise Residence Inn','Lake Terrace','Tiger Bay Apartments')
rej('mobile home park','Hidden Oaks MHP','Hidden Oaks')
rej('single house, duplex, personal map pin or one ad; no building behind it','Duplex 3 blocks from Stadium','Toonvile','The Gainesville Retreat – Comfortable Living Near UF','Private tiny house close to campus','Townhome close to campus','RECENTLY UPDATED 4/2 House with in Pine Estates - Available','Furnished Private Suite Near UF: Spring 2027 Sublease','KAISER CENTER STUDIO APARTMENT','Apartment 32','The Wasp Nest',"Val's Flat",'House','Upstairs of duplex','SPRING/SUMMER 2027 SUBLEASE - furnished, next to Fraternity','2707 NW 4th Ave',"Casa Martha Scholars' Residence: Rm. for summer 2027 in quie",'BRAND NEW CONSTRUCTION / PLEASANT PARK','320 SE 3rd ST Building A','1307 NW 6th St Apartment','Spyglass apartments','2348 SW 34th Place','4877 NW 42ND ROAD','Mile Run PH II','MAGNOLIA PLACE TWNHMS','230 NW 76th Drive','6907 SW 44TH AVENUE','DEER RRUNS/D PH I','Furnished Fabulous Victorian','Apartment','Apartment by Associates Realty','Haystacks','Shell Rock Villas','Grand Oaks Tower',"Sarah's Condo Glissando","Gina's house",'Lenora McGowan apartment','Tower Village Apartments','Sterling Place','Reid’s House','1040 SW 4th Ave','Tipton Terrace Apartments','Orange & Blue House','The Rat Canyon','Holiday Garden Apartments','204 NW 3rd St','3312 W UNIVERSITY AVE','gainesville apartment','Brookwood',"Shannon's House",'Maddux residence','Preserve','Elizabeth Gardens','Wood River Apartments','Williston Pointe Apartments','Phoenix Villas','Azalea Park','Abbington Oaks','Bailey Estates','Bella Vista Village','The Sanders House & Apartments','Graduate II Apartments','Gazebo Gardens')
rej('plex under about 5 units on the parcel record','Alligator Alley Apartments','Woodcrest','Little Pines Apartments',"Robert O'Brian Apartments")
rej('under 20 units, no leasing site, only a pin or a directory name','Suburban Apartments','Mossy Oaks Townhomes','Five Oaks Apartment','McCoy Apartments','Victoria Apartments of Gainesville','Creek Forest')
rej('individually owned condos or fee-simple townhomes over 6 km out, no manager site, not in the UF directory','Sparrow Condominiums','Woodside Villas','Cricket Club II','The Gables Condominiums','Mill Pond','Mill Pond and Monticello Condominiums','Madison Square at Millpond','Hailey Forest Condominiums','Pebble Creek Villas')
rej('unit listing for a 68-unit condo whose name no source gives','1717 NW 23rd Ave')
R=[r for r in R if r]
al('Highbranch Gainesville','Highbranch Gainesville',D)
import reddit_merge; reddit_merge.apply(R,add,keep)
N=[b['canonical_name'] for b in json.load(open('roster_final.json'))]
for r in R:
    o=r['original_name']
    if r['status']!='ADD' and o not in N:
        m=[n for n in N if n.startswith(o)] if len(o)>=38 else []
        if len(m)==1: r['original_name']=m[0]
        else: print('NO ROW',o)
ren={r['canonical_name']:r['original_name'] for r in R if r['status']=='KEEP' and r.get('canonical_name')}
for r in R:
    if r['status']=='ALIAS_TO': r['alias_to']=ren.get(r['alias_to'],r['alias_to'])
json.dump({'resolutions':R},open('resolutions.json','w'),indent=1,ensure_ascii=False)
from collections import Counter; print(Counter(r['status'] for r in R))
