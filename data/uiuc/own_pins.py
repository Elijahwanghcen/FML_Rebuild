"""Hand-checked pins for own-site buildings the detectors could not read (or read only through text_plan_list, which the
production refresh refuses). Tested live here; merged into listing_config.json by merge_pins.py."""
import sys,json,concurrent.futures as cf
sys.path.insert(0,'../../aggregator')
import listing_adapters as LA,http_extractors as HX, listing_adapters_extra
def T(url,pats,**k): return ('text_rows',url,dict(dict(patterns=pats,no_page_images=True),**k))
YR='per person for the academic year, not a monthly rent'
BK='https://entrata.%s/?is_responsive_snippet=1&snippet_type=website&occupancy_type=1'
SNIP=r'\(img: [^)]{1,60}\) (?!\(img)(?P<name>[A-Z][\w :&+\'-]{2,45}?) Beds / Baths (?P<beds>\d|Studio)\D{0,6}/ (?P<baths>[\d.]+) ba Rent Total Monthly Leasing Price (?:From )?\$(?P<price>[\d,]+).{0,60}?Sq\. Ft (?P<sqft>[\d,]+)'
def NEV(street): return T('https://nevesgroup.managebuilding.com/Resident/public/rentals',[dict(pattern=r'\) '+street+r' - (?P<name>\w+) .{0,60}?IL \d{5} (?P<beds>\d) Bed \| (?P<baths>[\d.]+) Bath(?: \| (?P<sqft>[\d,]+) sqft)? .{0,360}?\$(?P<price>[\d,]+) available',label='Unit {name}',price_basis='listed_unit')],empty_label='manager portal is live; no unit of this building is listed today')
OWN={
'Town & Country Apartments':T('https://www.liveattownandcountry.com/urbana/town-country/conventional/',[dict(pattern=r'\) (?P<name>[A-Z]\w+) (?P<beds>\d) Beds? / (?P<baths>[\d.]+) Baths? . (?P<sqft>[\d,]+) sq\. ft Total Monthly Leasing Price From \$(?P<price>[\d,]+)'),dict(pattern=r'\) (?P<name>[A-Z]\w+) (?P<beds>\d) Beds? / (?P<baths>[\d.]+) Baths? . (?P<sqft>[\d,]+) sq\. ft View Details Waitlist Available',availability='waitlist, no price shown')],fetch='render'),
'Newman Hall':T('https://sjcnc.org/live/payment-and-pricing',[dict(pattern=r'(?P<name>South Double(?= & South Triple)|North Double Suite|North Semi-Private Single Room) (?:& South Triple Room )?from \$[\d,]+ Pricing for .{10,80}? for 2027-2028 is: 14 meals/week \$(?P<price>[\d,]+) \(annual\)',label='{name} (14 meals a week)',price_basis='per_academic_year'),dict(pattern=r'(?P<name>South Double(?= & South Triple)|North Double Suite|North Semi-Private Single Room) (?:& South Triple Room )?from \$[\d,]+ Pricing for .{10,80}? for 2027-2028 is: 14 meals/week .{10,110}?21 meals/week \$(?P<price>[\d,]+) \(annual\)',label='{name} (21 meals a week)',price_basis='per_academic_year')],note='2027-2028 room and board, '+YR+'; South Triple has the South Double price'),
'Chapter':T('https://www.chapteruiuc.com/rooms-rates',[dict(pattern=r'(?P<name>Double Room|Single Room) - 19 Meals Per Week \$(?P<price>[\d,]+)(?:\.\d\d)? (?:(?!Add to cart).){0,200}?Contract Length: August 1 - May 31',label='{name} (19 meals a week)',price_basis='per_academic_year')],section=['FULL SCHOOL YEAR'],note='room and board Aug 1 to May 31, '+YR),
'Windsor West':('duda_appfolio_feed','https://www.windsorwest.com/availability',dict(feed_url='https://www.windsorwest.com/rts/collections/public/730ac0fa/runtime/collection/appfolio-listings/query-data?pageSize=100',address_match=['2502 Fields South'])),
'The Legends':('duda_appfolio_feed','https://www.thelegendschampaign.com/availability',dict(feed_url='https://www.thelegendschampaign.com/rts/collections/public/776f851f/runtime/collection/appfolio-listings/query-data?pageSize=100',address_match=['4422 Nicklaus'])),
'1005 E Colorado Ave':('appfolio_plan_ads','https://ram.appfolio.com/listings',dict(city='Urbana',address_match=['1005 E Colorado'],unit_cards=True,no_page_images=True)),
'The Courtyard on Randolph':NEV(r'71[357] S\. Rand\w+ St\.'),'306 W Hill St':NEV(r'306 W\. Hill'),'2006-2008 Vawter St':NEV(r'200[68] Vawter St'),'511 W Oregon Ave':NEV(r'511 W\w*\.? Oregon\w*(?: \w+\.?)?'),
'Presby Hall':T('https://presbyhall.com/rates/',[dict(pattern=r'(?P<name>Standard Double|Deluxe Double \+ Bathroom|Single) \$(?P<price>[\d,]+)',price_basis='per_academic_year')],section=['Room Annual','Board Annual'],note='2026-2027 room only, '+YR+'; meal plan is extra'),
'Bromley Hall':T('https://bromleyhall.com/rooms-rates/',[dict(pattern=r'(?P<name>Single|Standard Double|(?<!Corner )Deluxe Double|Corner Deluxe Double|Triple|Quad) All meals \$(?P<price>[\d,]+)(?:\.\d\d)?',label='{name} (all meals)',price_basis='per_academic_year'),dict(pattern=r'(?P<name>Single|Standard Double|(?<!Corner )Deluxe Double|Corner Deluxe Double|Triple|Quad) All meals \$[\d,.]+ Any 2 meals \$(?P<price>[\d,]+)(?:\.\d\d)?',label='{name} (any 2 meals)',price_basis='per_academic_year')],note='room and board, '+YR),
'Hendrick House':T('https://www.hendrickhouse.com/',[dict(pattern=r'(?P<name>(?:East|West) [A-Z][\w ]{3,40}? with \d+ Meals) Academic Year Per Installment \$(?P<price>[\d,]+)',price_basis='per_academic_year')],note='AY 2026-27 room and board, '+YR),
'Armory House':T('https://www.armoryhouse.com/living-options/rates-availability',[dict(pattern=r'(?P<name>(?:Main (?:Double|Single)|Deluxe Double|Suite ?& Corner Single|Suite Double) . \d+ meals) \$(?P<price>[\d,]+)',price_basis='per_academic_year')],section=['Fall 2026 - Spring 2027'],note='room and board, '+YR),
'75 Armory':('ugroup_property_json','https://ugroupcu.com/property-details/75-e-armory-champaign',dict(seo_url='75-e-armory-champaign',no_page_images=True)),
'315 E University Ave':T('https://midtownpropcu.com/available-uiuc-apartments/',[dict(pattern=r'(?P<name>Unit \d{3}) . \$(?P<price>[\d,]+)/month',beds=2,price_basis='listed_unit')],note='whole unit'),
'The Atrium':T('https://www.atriumurbana.com/apartments/',[dict(pattern=r'Single Bedroom [^$]{0,80}\$(?P<price>\d+)/room',name='Entire unit, rent per room',price_basis='advertised_from',note='per bedroom'),dict(pattern=r'Four Bedroom [^$]{0,80}\$(?P<price>\d+)/room',name='Four Bedroom, shared',beds=4,price_basis='advertised_from',note='per bedroom')]),
'Amber Pointe Apartments':T('https://amber-pointe-apartments.com/floor-plans/',[dict(pattern=r'\$(?P<price>[\d,]+) (?P<name>One Bedroom|Two Bedroom) (?P<beds>\d) Bed, (?P<baths>\d) Bath (?P<sqft>[\d,]+)')]),
'Windcrest Apartments':T('https://www.windcrestapts.com/floor-plans/',[dict(pattern=r'(?P<name>Studio|1 Bed|2 Bed) (?:Bedrooms: (?P<beds>\w+)) Bathrooms: (?P<baths>\d) Square Ft: (?P<sqft>\d+).{0,40}?Rent: \$(?P<price>\d+)')]),
'Octave':T('https://liveatoctave.com/floor-plans/',[dict(pattern=r'\) (?P<name>[A-D]\d) (?P<beds>\d) Bed / (?P<baths>\d) Bath (?P<sqft>[\d,]+) SQ FT \$(?P<price>[\d,]+)',note='per bedroom')],fetch='auto'),
'West Quad':T('https://westquad.com/floor-plans/',[dict(pattern=r'\) (?P<name>\dBR/[\d.]+BA[^|$]{0,40}?) (?P<beds>\d) bd \| (?P<baths>[\d.]+) bth \| (?P<sqft>[\d,]+) sqft Starting at \$(?P<price>[\d,]+)',note='per bedroom')],fetch='render'),
'Greencrest Apartments':T('https://greencrestapartments.com/available',[dict(pattern=r'(?P<beds>\d) Bedroom \+ (?P<baths>\d) Bathroom (?P<name>Unit Type \w+) . (?P<sqft>[\d,]+) Square Feet \$(?P<price>[\d,]+)/month')],fetch='render'),
'Watersedge Apartments':T('https://www.watersedgeapartments.net/apartments/il/champaign/floor-plans',[dict(pattern=r'(?P<name>(?:Mediterranean|Atlantic|Pacific|Caribbean|Baltic)-Level \d) (?P<beds>\d) Beds? (?P<baths>[\d.]+) Baths? (?P<sqft>[\d,]+)(?: - [\d,]+)? Sq\.Ft (?:Starting at: )?\$(?P<price>[\d,]+)')],fetch='render'),
'Willow on the Pond':T('https://www.willowonthepond.com/floor-plans.html',[dict(pattern=r'(?P<name>The \w+) (?P<beds>\d) Bed / (?P<baths>\d) Bath . (?P<sqft>[\d,]+) Sq Ft .{0,220}?Starting At \$(?P<price>[\d,]+)',price_basis='advertised_from')]),
'Element on Main':T('https://chooseelement.com/floor-plans/',[dict(pattern=r'(?P<name>(?:Studio|[123] Bedroom) Apartment) .{0,40}?\$(?P<price>[\d,]+)',price_basis='advertised_from')],fetch='render'),
'University Park Apartments':T('https://universityparkurbana.com/floorplans',[dict(pattern=r'(?P<name>One Bedroom|Two Bedroom) \$(?P<price>[\d,]+) Bedrooms: (?P<beds>\d) \| Bathrooms: (?P<baths>[\d.]+) (?P<sqft>[\d,]+) Sq')]),
'Parkside Apartments':T('https://cuparkside.securecafe.com/onlineleasing/parkside-9/floorplans.aspx',[dict(pattern=r'(?P<beds>\d) Bed - (?P<baths>\d) Bath \| (?P<sqft>[\d,]+) Sq\.Ft\. (?P<name>[^(]{5,60}?) \(img.{0,90}?Starting at \$(?P<price>[\d,]+)')],fetch='render'),
'Stone Ridge Square Apartments':T('https://stoneridgesquare.securecafe.com/onlineleasing/stone-ridge-square/floorplans.aspx',[dict(pattern=r'(?P<beds>\d) Bed - (?P<baths>\d) Bath \| (?P<sqft>[\d,]+) Sq\.Ft\. (?P<name>[^(]{5,60}?) \(img.{0,90}?Starting at \$(?P<price>[\d,]+)')],fetch='render'),
'Baytowne Apartments':T(BK%'baytowne.net/champaign/baytowne-apartments-llc',[dict(pattern=SNIP)]),
'Westgate Apartments':T(BK%'westgateapts.net/champaign/westgate-apartments-llc',[dict(pattern=SNIP)]),
'Hub on Campus Champaign':T('https://hubchampaign.prospectportal.com/champaign/hub-champaign',[dict(pattern=r'(?P<name>[A-Z0-9][\w]*(?: (?!Studio,|\d Bed)[\w]+){0,3}?) (?P<beds>Studio|\d Bed), (?P<baths>[\d.]+) Bath, (?P<sqft>[\d,]+)\+? SqFt \d+ Space Options? Available \$(?P<price>[\d,]+)',note='per bedroom')],fetch='render'),
'Burnham 310':T('https://burnham310.com/floor-plans/',[dict(pattern=r'\) (?P<name>[A-E]\d) (?:(?P<beds>\d) Bedroom|Studio)(?: with Study)? \| (?P<baths>\d) Bath (?:\$(?P<price>[\d,]+) )?Apply',note='per bedroom')],fetch='render'),
'The Lodge on Hill':T('https://www.lodgeonhill.com/apartments/',[dict(pattern=r'(?P<name>Apartment \d{4}) - Leased .{3,45}?(?P<beds>\d)(?:-\d)? bedroom / (?P<baths>[\d.]+) bath (?P<sqft>[\d,]+) SF',note='leased; site says August 2027 availability is posted in February 2027')]),
'Crescent Pointe Apartments':T('https://crescentpointechampaign.com/',[dict(pattern=r'(?P<beds>\d) BEDROOMS? (?P<baths>\d) BATHROOMS? [\w, ]{3,18}? \$(?P<price>[\d,]+) (?:Apartment )?(?P<name># \d+-\d+)',label='Unit {name}',price_basis='listed_unit')],fetch='auto',empty_label='no unit listed today'),
'Vinewood Apartments':T('https://www.vinewoodapartments.com/',[dict(pattern=r'Pricing \$(?P<price>\d+)',name='Studio',beds=0,baths=1),dict(pattern=r'Pricing \$\d+ \$(?P<price>\d+)',name='1Br/1Ba',beds=1,baths=1),dict(pattern=r'Pricing \$\d+ \$\d+ \$(?P<price>\d+)-(?P<price_hi>\d+)',name='2Br/1Ba',beds=2,baths=1)]),
'411 East Park':T('https://www.411park.net/apartments.html',[dict(pattern=r'Each apartment is (?P<sqft>\d+) sq\. ft\., with (?P<beds>\d) bedrooms and (?P<baths>\d) full baths',name='2 Bedroom / 2 Bath',note='site prints no rent')]),
'Legacy202':('jonah_detail_json','https://legacy202.com/floorplans/',{}),
'Maywood Apartments':('jonah_detail_json','https://maywoodapts.com/floorplans/',{}),
'Aspen Court Apartments':('jsonld_floorplans','https://www.liveataspencourturbana.com/',{}),
'Yugo Champaign South 3rd Lofts':('entrata_pp','https://yugochampaignsouth3rdlofts.prospectportal.com/champaign/yugo-champaign-south-3rd-lofts',{}),
'Seven07':('entrata_pp','https://liveseven07.prospectportal.com/champaign/seven07',{}),
'Yugo Urbana Illinois':('yugo_rsc','https://yugo.com/en-us/global/united-states-of-america/urbana-il/yugo-urbana-illinois/rooms',{}),
}
for _n,_a in {'112 E Green St':r'112 E\. Green St','202 E John St':r'202 E\. John St','Skyline Tower':r'519 E\. Green St\.?','410 E Green St':r'410 E\. Green St\.?','Skyline West':r'509 E\. Green St\.?','406 E Green St':r'406 E\. Green St\.?','408 E Green St':r'408 E\. Green St\.?'}.items():
    OWN[_n]=T('https://bankierapartments.com/wp-admin/admin-ajax.php?action=propertysearch',[dict(pattern=_a+r' Champaign IL 61820 \$(?P<price>\d+)(?:-(?P<price_hi>\d+))?',name='property-wide advertised range',price_basis='advertised_range',note='manager property search, all bedroom types together')])
# bedroom-priced communities: own wording, or the plan rents themselves (rent per plan flat or falling as bedrooms go up)
SAYS={'309 Green':'ACC per-person installments','The Tower at Third':'ACC per-person installments','The Suites at Third':'ACC per-person installments','Legacy202':'site: pricing is listed per person','Maywood Apartments':'site: pricing is listed per person','Lancaster Apartments':'site: pricing is listed per person','Burnham 310':'site: individual per-bed leases','Latitude':'site: per person, 12 installments','Mosaic':'site: /bed/month','Capstone Quarters':'site: rent is priced per bedroom','The Village at Colbert Park':'site: per-person contracts, per installment','The Dean Campustown':'site: per installment','The Foundry':'site: lease per person','The Atrium':'site: /room','The Cottages at Illinois':'reader: per bed'}
INFER=['The Rive Champaign','HERE Champaign','Octave','Campus Circle','West Quad','Pacifica on Green','512 E Green St','The Forge on Lincoln','Seven07','Hub on Campus Champaign','Yugo Urbana Illinois','Yugo Champaign South 3rd Lofts']
BYBED={**SAYS,**{n:'plan rents are flat or fall as bedrooms go up, so the price is per bedroom' for n in INFER}}
DORM={'Newman Hall','Chapter','Presby Hall','Bromley Hall','Hendrick House','Armory House','Illini Tower'}
def run(n):
    bk,u,p=OWN[n]
    try: r,st=LA._run({'backend':bk,'url':u,'params':p})
    except Exception as e: r,st=[],repr(e)[:120]
    return n,st,r
if __name__=='__main__':
    want=[n for n in OWN if not sys.argv[1:] or n in sys.argv[1:]]; old={}
    try: old=json.load(open('cache/own_pins_test.json'))
    except Exception: pass
    with cf.ThreadPoolExecutor(2) as ex:
        for n,st,r in ex.map(run,want):
            old[n]=[len(r),sum(bool(x.get('base_rent')) for x in r)]
            print(n,st[:60],old[n],[(x['unit_or_floorplan_label'],x['beds'],x['baths'],x['sqft'],x['base_rent']) for x in r[:9]],flush=True)
    json.dump(old,open('cache/own_pins_test.json','w'),indent=1)
