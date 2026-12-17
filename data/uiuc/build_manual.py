"""located.json + hand list -> cand_manual.json (roster candidates) and plex_dropped.json (every manager-listed address dropped, with the reason)."""
import json,re,math
from collections import Counter,defaultdict
L=json.load(open('cache/located.json')); LEAD={'DailyIllini','Places'}; C0=(40.1080,-88.2280)
by=defaultdict(dict)
for e in L: by[e['city'] or 'Champaign'].setdefault(e['key'],e)
# nickname, else address. (canonical, [aliases]) : names seen on the manager's page, Google or the student paper
NICK={'711 s fourth':'The VUE','1007 w university|U':'The Den','309 e springfield':'ICON Apartments','709 w green|U':'Carriage Lane Apartments','705 e colorado|U':'Colorado Oaks','806 w green|U':'Eastview Apartments',
'204 w washington|U':'Old Towne Apartments','310 s first':'Midtown Plaza','601 s first':'Healey Place','605 s fourth':'The Peer','604 w stoughton|U':'Smith Apartments','1110 w stoughton|U':'Stoughton-Goodwin Apartments','401 e chalmers':'Illini Manor','505 s fifth':'The Station',
'508 e john':'Johnstowne Apartments','616 e green':'Green Street Towers','707 s sixth':'Lando Place','507 e green':'The Summit','601 s sixth':'Campus Center','509 e green':'Skyline West','519 e green':'Skyline Tower','707 s third':'The Suites at Third','302 e john':'The Tower at Third','309 e green':'309 Green',
'502 w green|U':'Campus Oaks Apartments','901 w western|U':'901 Western','217 s neil':'217 Neil','520 n neil':'520 Neil','17 e university':'The Inman','202 n race|U':'Stratford Residence','906 s locust':'Locust III','303 s busey|U':'Busey Court','1103 s euclid':'Armory Towers','2414 n neil':'2414 Neil','305 w washington':'305 Lofts','401 s wright':'Mosaic','1005 s second':'1005 S Second St','209 n harvey|U':None}
# communities with several street numbers (or no manager-list entry): name,address,city,lat,lng(None=geocode),url,manager,[member keys],[aliases]
_G=__import__('json').load(open('cache/master.json'))['gis']; WW=['2502 fields s']+[k for k,v in _G.items() if 'Windsor West Apartments' in v['names']]; LG=['4422 nicklaus']+[k for k,v in _G.items() if 'The Legends Apartments' in v['names']]
GROUPS=[
('The Avenue Court','407 E University Ave','Champaign','https://ugroupcu.com/property-details/407-e-university-champaign','University Group',['407 e university','413 e university'],['Avenue Court Apartments','407 E University Ave']),
('Rally Apartments','303 E Clark St','Champaign','https://ramshaw.com/properties/rally-apartments/','Ramshaw',['303 e clark','305 e clark'],[]),
('Capstone Quarters','1901 N Lincoln Ave','Urbana','https://www.capstonequarters.com/','Ramshaw',['1901 n lincoln','1905 n lincoln','1903 n lincoln'],[]),
('Healey Gardens','607 W Healey St','Champaign','https://www.roysebrinkmeyer.com/property-page/healey-gardens','Royse + Brinkmeyer',['607 w healey','609 w healey','611 w healey'],['Healey Street Apartments']),
('Clark Street Apartments','307 W Clark St','Champaign','https://www.roysebrinkmeyer.com/property-page/307-311-w-clark-street','Royse + Brinkmeyer',['307 w clark','309 w clark','311 w clark'],['307-311 W Clark St']),
('312 W Clark St','312 W Clark St','Champaign','https://www.roysebrinkmeyer.com/property-page/312-w-clark-street','Royse + Brinkmeyer',['312 w clark'],[]),
('State Street Apartments','307 S State St','Champaign','https://www.roysebrinkmeyer.com/property-page/state-street','Royse + Brinkmeyer',['307 s state','309 s state'],['307 S State St','309 S State St']),
('507-509 W Green St','507 W Green St','Champaign','https://www.roysebrinkmeyer.com/property-page/green-street','Royse + Brinkmeyer',['507 w green','509 w green'],['Green Street by Royse + Brinkmeyer']),
('The Pilot','310 S Prairie St','Champaign','https://www.roysebrinkmeyer.com/pilot','Royse + Brinkmeyer',['310 s prairie','312 s prairie','314 s prairie','316 s prairie'],['Prairie Place Apartments','Alley Lofts','Prairie Townhomes','State Street Flats']),
('Stonegate Village','2403 W Springfield Ave','Champaign','https://www.roysebrinkmeyer.com/stonegate-village','Royse + Brinkmeyer',['2403 w springfield'],[]),
('Westwood Village','2503 W Springfield Ave','Champaign','https://www.roysebrinkmeyer.com/property-page/westwood-village','Royse + Brinkmeyer',['2503 w springfield'],[]),
('Ginger Creek Apartments','404 Ginger Bend Dr','Champaign','https://www.roysebrinkmeyer.com/property-page/ginger-creek','Royse + Brinkmeyer',['401 ginger bend','408 ginger bend','410 ginger bend'],[]),
('Prospect Pointe','401 W Curtis Rd','Savoy','https://www.roysebrinkmeyer.com/property-page/prospect-pointe','Royse + Brinkmeyer',['401 w curtis','301 w curtis'],[]),
('Garden Court Apartments','1001 Francis Dr','Champaign','https://www.jsjmanagement.com/garden-court','JSJ Management',['1001 francis'],[]),
('State & Cedar','1407 S State St','Champaign','https://www.jsjmanagement.com/state-cedar','JSJ Management',['1407 s state','310 cedar'],[]),
('Westbury Townhomes','1801 W John St','Champaign','https://www.jsjmanagement.com/copy-of-302-w-clark-st','JSJ Management',['1801 w john'],[]),
('314-318 S State St','314 S State St','Champaign','https://www.jsjmanagement.com/luxe-district','JSJ Management',['314 s state','318 s state'],['Lofts on State','Luxe District']),
('Hessel on the Park','1862 Valley Rd','Champaign','https://www.hesselparkapartments.com/','Community Property Management',['1862 valley'],[]),
('Michigan East Apartments','404 E Michigan Ave','Urbana','https://www.michiganeastapts.com/','Community Property Management',['306 e michigan','404 e michigan'],[]),
('500 E Michigan Ave','500 E Michigan Ave','Urbana','https://www.cpm-apts.com/communities.html','Community Property Management',['500 e michigan'],[]),
('Harding Brighton, Elm & Grove','1301 E Harding Dr','Urbana','https://www.cpm-apts.com/communities.html','Community Property Management',['1301 e harding','1302 e brighton','406 e elm','201 s grove'],['Harding Brighton']),
('Victoria Point Apartments','2302 W John St','Champaign','https://champaignilapartments.com/','Community Property Management',['2302 w john'],[]),
('Woodcrest Apartments','2003 W John St','Champaign','https://www.cpm-apts.com/communities.html','Community Property Management',['701 hollycrest','2003 w john'],[]),
('Willow on the Pond','522 Kenwood Rd','Champaign','https://www.willowonthepond.com/','Community Property Management',['522 kenwood'],[]),
('Lincolnshire West','1515 W Kirby Ave','Champaign','https://www.lincolnshirewest.com/','Fairlawn',['1507 w kirby','1509 w kirby','1511 w kirby','1513 w kirby','1517 w kirby','1515 w kirby','1510 lincolnshire','1523 lincolnshire','1527 lincolnshire'],[]),
('Fairlawn Village','300 E Fairlawn Dr','Urbana','https://www.fairlawncu.com/Residential-Communities','Fairlawn',['300 e fairlawn','334 e fairlawn','906 s vine','912 s vine'],[]),
('Sterling on First','117 Sterling Ct','Savoy','https://www.sterlingonfirst.com/','Fairlawn',['114 sterling','107 sterling','116 sterling','112 sterling','108 sterling','103 sterling','110 sterling','117 sterling'],[]),
('Southwood Crossing','1915 S Mattis Ave','Champaign','https://www.southwoodcrossing.com/','Fairlawn',['1915 s mattis','1915 mattis'],[]),
('2401 Clayton','2401 Clayton Blvd','Champaign','https://www.fairlawncu.com/Residential-Communities','Fairlawn',['2401 clayton'],['2401 Clayton Blvd']),
('Southwest Place','2502 Myers Ct','Champaign','https://ramshaw.com/properties/southwest-2502-myers/','Ramshaw',['2502 myers','2504 myers','2508 myers','2510 myers','1901 karen','1907 nancy','2504 leeper','2517 leeper','2509 leeper','2503 leeper','2403 leeper','2404 leeper'],[]),
('Park Place Apartments','1117 Plymouth Dr','Champaign','https://ramshaw.com/properties/park-place-champaign/','Ramshaw',['1117 plymouth','1119 plymouth'],[]),
('Colony West','501 S Mattis Ave','Champaign','https://www.colony-property.com/properties/colony-west','Colony Property Management',['35 colony west'],[]),
('Colony Court Townhomes','502 S Mattis Ave','Champaign','https://www.colony-property.com/properties/colony-court','Colony Property Management',['502 s mattis'],[]),
('Eastland Apartments','1905 N Cunningham Ave','Urbana','https://ramshaw.com/properties/eastland-apartments/','Ramshaw',['1905 n cunningham','1905 n cun'],[]),
('Park Vista','2402 Highview Ct','Champaign','https://ramshaw.com/properties/park-vista/','Ramshaw',['2402 highview','2406 highview','2403 high view'],[]),
('Queen Anne Apartments','803 W Illinois St','Urbana','https://wamplerapartments.com/listings/queen-anne-east-1-bedroom/','Wampler',['803 w illinois','805 w illinois'],['Queen Anne East','Queen Anne West']),
('Busey Terrace','505 S Busey Ave','Urbana','https://wamplerapartments.com/listings/busey-terrace-1-bedroom/','Wampler',['505 s busey'],[]),
('Fireside','711 W Main St','Urbana','https://wamplerapartments.com/listings/fireside/','Wampler',['711 w main'],['Fireside Apartments']),
('Gateway','807 W Illinois St','Urbana','https://wamplerapartments.com/listings/gateway/','Wampler',['807 w illinois','809 w illinois'],['Gateway Apartments']),
('Nevada Stakes','808 W Nevada St','Urbana','https://wamplerapartments.com/listings/nevada-stakes-1-bedroom/','Wampler',['808 w nevada'],[]),
('112 N Neil St','112 N Neil St','Champaign','https://wamplerapartments.com/listings/neil-street-1-bedroom/','Wampler',['112 n neil'],['Neil Street Lofts']),
('Clarkside','406 W Clark St','Champaign','https://wamplerapartments.com/listings/clarkside-1-bedroom/','Wampler',['406 w clark'],[]),
('308 N State St','308 N State St','Champaign','https://wamplerapartments.com/listings/state-street/','Wampler',['308 n state'],['State Street by Wampler']),
('San Carlos','308 N Prairie St','Champaign','https://wamplerapartments.com/listings/san-carlos-1-bedroom/','Wampler',['308 n prairie'],['San Carlos Apartments']),
('Hub on Campus Champaign','812 S Sixth St','Champaign','https://huboncampus.com/champaign/','Core Spaces',['812 s sixth'],['Hub on Campus Champaign - Daniel']),
('The Dean Campustown','708 S Sixth St','Champaign','https://www.thedean.com/','',['708 s sixth'],['The Dean','The Academy Campustown']),
('Illini Tower','409 E Chalmers St','Champaign','https://www.illinitoweruiuc.com/','',['409 e chalmers'],[]),
('512 E Green St','512 E Green St','Champaign','https://www.512greenstreet.com/','',['512 e green'],['512 Green']),
('Seven07','707 S Fourth St','Champaign','https://liveseven07.com/','',['707 s fourth'],['Seven07 Champaign']),
('The Rive Champaign','212 E Green St','Champaign','https://www.therivechampaign.com/','',['212 e green'],['The Rive']),
('Yugo Champaign South 3rd Lofts','512 S Third St','Champaign','https://yugo.com/en-us/global/united-states-of-america/champaign-il/south-3rd-lofts','Yugo',['512 s third'],['Midtown Lofts','South 3rd Lofts']),
('Burnham 310','310 E Springfield Ave','Champaign','https://burnham310.com/','',['310 e springfield'],[]),
('Lancaster Apartments','112 E Chalmers St','Champaign','https://lancasterapts.com/','',['112 e chalmers'],[]),
('Octave','210 S Fourth St','Champaign','https://liveatoctave.com/','',['210 s fourth','202 s fourth'],[]),
('Latitude','608 E University Ave','Champaign','https://www.livelatitude.com/','',['608 e university','508 e university'],['Latitude Student Housing']),
('Maywood Apartments','51 E John St','Champaign','https://maywoodapts.com/','',['51 e john'],[]),
('411 East Park','411 E Park St','Champaign','https://www.411park.net/','',['411 e park'],[]),
('HERE Champaign','308 E Green St','Champaign','https://www.herechampaign.com/','',['308 e green','312 e green'],['HERE']),
('Legacy202','202 E Daniel St','Champaign','https://legacy202.com/','',['202 e daniel'],['Legacy202 Apartments']),
('75 Armory','75 E Armory Ave','Champaign','https://www.75armory.com/','',['75 e armory'],[]),
('Pacifica on Green','28 E Green St','Champaign','https://www.pacificaongreen.com/','',['28 e green'],[]),
('West Quad','29 E Green St','Champaign','https://www.westquad.com/','',['29 e green'],[]),
('315 E University Ave','315 E University Ave','Champaign','https://midtownpropcu.com/','Midtown Properties',['315 e university'],[]),
('University Park Apartments','904 N Broadway Ave','Urbana','https://universityparkurbana.com/','Green Street Realty',['904 n broadway'],['University Park']),
('Mosaic','401 S Wright St','Champaign','https://mosaicchampaign.com/','Smile Student Living',['401 s wright'],['Mosaic Champaign']),
('The Hickory Street Apartments','513 N Hickory St','Champaign','https://rdi.properties/the-hickory-street-apartments','RDI Properties',['513 n hickory'],[]),
('Uptown on Columbia','529 N Hickory St','Champaign','https://rdi.properties/uptown-on-columbia','RDI Properties',['529 n hickory','519 n hickory'],[]),
('The Lodge on Hill','202 W Hill St','Champaign','https://www.lodgeonhill.com/','',['202 w hill'],[]),
('The Flats at The Venue CU','51 E Main St','Champaign','https://www.thevenuecuflats.com/','',['51 e main'],[]),
('Bromley Hall','910 S Third St','Champaign','https://bromleyhall.com/','',['910 s third'],[]),
('Hendrick House','904 W Green St','Urbana','https://www.hendrickhouse.com/','Hendrick House',['904 w green'],[]),
('Presby Hall','805 S Fifth St','Champaign','https://www.presbyhall.com/','',['805 s fifth'],[]),
('Armory House','1010 S Second St','Champaign','https://www.armoryhouse.com/','',['1010 s second','1008 s second','1009 s second'],[]),
('Campus Circle','1010 W University Ave','Urbana','https://www.campuscircleapartments.com/','',['1010 w university'],['Campus Circle Urbana']),
('Yugo Urbana Illinois','410 N Lincoln Ave','Urbana','https://yugo.com/en-us/global/united-states-of-america/urbana-il/','Yugo',['410 n lincoln'],['Yugo Urbana Illini']),
('Greencrest Apartments','708 W Green St','Urbana','https://greencrestapartments.com/','',['708 w green'],[]),
('The Chandlery','611 W Oregon St','Urbana','https://www.urbanachandlery.com/','',['611 w oregon'],[]),
('The Cottages at Illinois','905 Welch Dr','Urbana','https://thecottagesillinois.com/','',['905 welch'],[]),
('Element on Main','502 W Main St','Urbana','https://chooseelement.com/','',['502 w main'],['Element on Main Apartments']),
('903 N Lincoln Ave','903 N Lincoln Ave','Urbana','https://www.1lproperties.com/','1L Properties',['903 n lincoln'],[]),
('Edge of Mall Apartments','109 W Illinois St','Urbana','https://www.pacificmgt.net/','Pacific Management',['109 w illinois'],[]),
('The Forge on Lincoln','1321 N Lincoln Ave','Urbana','https://www.theforgeonlincoln.com/','',['1321 n lincoln'],['ONYX','Onyx Apartments']),
('The Foundry','1601 N Lincoln Ave','Urbana','https://www.thefoundryui.com/','',['1601 n lincoln'],['The LINC','The Linc Apartments']),
('The Atrium','1306 N Lincoln Ave','Urbana','https://www.atriumurbana.com/','',['1306 n lincoln'],[]),
('Vinewood Apartments','1200 S Vine St','Urbana','https://www.vinewoodapartments.com/','',['1200 s vine'],[]),
('Parkside Apartments','1205 E Florida Ave','Urbana','https://www.m2regroup.com/','M2 Residential',['1205 e florida'],[]),
('Stone Ridge Square Apartments','1714 E Colorado Ave','Urbana','https://www.m2regroup.com/','M2 Residential',['1714 e colorado'],[]),
('Crestview Apartments','1806 S Cottage Grove Ave','Urbana','https://www.rentchampaignurbana.com/','',['1806 s cottage grove'],[]),
('Mapleview Apartments','1806 W William St','Champaign','https://www.rentchampaignurbana.com/','',['1806 w william'],['Philo Estates','Colonial Plaza Apartments']),
('Windcrest Apartments','404 Edgebrook Dr','Champaign','https://www.windcrestapts.com/','',['404 edgebrook'],[]),
('Aspen Court Apartments','1557 Hunter St','Urbana','https://www.liveataspencourturbana.com/','',['1557 hunter'],[]),
('The Whitney','1601 E Florida Ave','Urbana','https://www.thewhitneyurbana.com/','',['1601 e florida'],[]),
('Amber Pointe Apartments','2002 E Amber Ln','Urbana','https://www.amber-pointe-apartments.com/','',['2002 e amber'],[]),
('Nantucket Cove Apartments','2001 Moreland Blvd','Champaign','https://www.liveatnantucketcove.com/','',['2001 moreland'],[]),
('Carisbrooke Apartments','2407 Hampshire Dr','Champaign','https://www.champaign-apartments.net/carisbrooke','',['2407 hampshire'],[]),
('Barrington Apartments','2541 W Springfield Ave','Champaign','https://www.champaign-apartments.net/barrington','',['2541 w springfield'],[]),
('Gentry Square Apartments','1712 Gentry Square Ln','Champaign','https://www.gentrysquareapartments.com/','',['1712 gentry square'],[]),
('Westgate Apartments','1600 W Bradley Ave','Champaign','https://www.westgateapts.net/','',['1600 w bradley'],[]),
('Crescent Pointe Apartments','621 Crescent Dr','Champaign','https://crescentpointechampaign.com/','',['621 crescent'],[]),
('Baytowne Apartments','1000 Baytowne Dr','Champaign','https://www.baytowne.net/','',['1000 baytowne','1095 baytowne'],[]),
('Hunters Pond Apartment Homes','2717 Hunters Pond Run','Champaign','https://www.hunterspond-apartments.com/','',['2717 hunters pond run'],['Hunters Pond']),
('Copper View Apartments','2002 W Bradley Ave','Champaign','https://www.rentcopperview.com/','',['2002 w bradley'],[]),
('Countrybrook Apartments','2502 W Springfield Ave','Champaign','https://www.liveatcountrybrook.com/','',['2502 w springfield','2612 w springfield'],[]),
('Watersedge Apartments','936 Waterview Way','Champaign','https://www.watersedgeapartments.net/','',['936 waterview'],[]),
('The Courtyard on Randolph','713 S Randolph St','Champaign','https://nevesgroup.com/property/715-s-randolph/','Neves',['713 s randolph','715 s randolph','717 s randolph'],['715 S Randolph St']),
('611 S State St','611 S State St','Champaign','https://www.jsjmanagement.com/','JSJ Management',['611 s state'],[]),
# Reddit final merge 12-15: found or corrected because students name them; each has its own or its manager's page
('Town & Country Apartments','1032 E Kerr Ave','Urbana','https://www.liveattownandcountry.com/','Peak Management',['1032 e kerr'],['Town and Country']),
('Newman Hall','604 E Armory Ave','Champaign','https://sjcnc.org/live','',['604 e armory'],[]),
('Chapter','1204 S Lincoln Ave','Urbana','https://www.chapteruiuc.com/','',['1204 s lincoln'],['Chapter at UIUC']),
('Windsor West','2502 Fields South Dr','Champaign','https://www.windsorwest.com/','Regency Multifamily',WW,['Windsor West Apartments']),
('The Legends','4422 Nicklaus Dr','Champaign','https://www.thelegendschampaign.com/','Regency Multifamily',LG,['The Legends Apartments & Homes','Legends Apartments']),
('Colorado Oaks','705 E Colorado Ave','Urbana','https://www.greenstrealty.com/properties/profile/705-e-colorado-ave','Green Street Realty',['705 e colorado'],['705 E Colorado Ave']),
('1005 E Colorado Ave','1005 E Colorado Ave','Urbana','https://ramshaw.com/properties/1005-colorado-urbana/','Ramshaw',['1005 e colorado'],[]),
('809 W Stoughton St','809 W Stoughton St','Urbana','https://www.smilestudentliving.com/property/809-w-stoughton','Smile Student Living',['809 w stoughton'],[]),
('808 W Springfield Ave','808 W Springfield Ave','Urbana','https://www.baileyapartments.com/apartment/808-w-springfield/','Bailey',['808 w springfield'],[]),
('306 W Hill St','306 W Hill St','Champaign','https://nevesgroup.com/property/306-w-hill-2/','Neves',['306 w hill'],[]),
('2006-2008 Vawter St','2008 Vawter St','Urbana','https://nevesgroup.managebuilding.com/Resident/public/rentals','Neves',['2008 vawter','2006 vawter'],[]),
('The Village at Colbert Park','100 Village Park Way','Savoy','https://villagecp.com/','',['100 village park'],[]),
]
# real buildings students rent that no first-party page covers (listing sites only): keep, on hold
HOLD=[('411 E Healey St','411 E Healey St',['411 e healey']), ('310 E Chalmers St', '310 E Chalmers St', ['310 e chalmers']), ('503 E Clark St', '503 E Clark St', ['503 e clark']), ('311 E White St', '311 E White St', ['311 e white']), ('110 E John St', '110 E John St', ['110 e john']), ('106-108 E John St', '108 E John St', ['106 e john', '108 e john']), ('57 E Healey St', '57 E Healey St', ['57 e healey']), ('807-809 S First St', '807 S First St', ['807 s first', '809 s first'])]

OUTER=6500; CORE=2600
def street(e):
    n,*w=e['key'].split(); suf=''
    for x in e['src']:
        m=re.search(r'\b(St|Street|Ave|Avenue|Dr|Drive|Ct|Court|Rd|Road|Ln|Lane|Pl|Blvd)\b\.?',x['name']+' '+e['address']+' '+(x.get('address') or ''))
        if m: suf={'Street':'St','Avenue':'Ave','Drive':'Dr','Court':'Ct','Road':'Rd','Lane':'Ln'}.get(m[1],m[1]); break
    AVE={'springfield','university','armory','oregon','nevada','iowa','western','lincoln','busey','gregory','mccullough','coler','harvey','michigan','florida','pennsylvania','columbia','washington','race','webber','anderson','cunningham','euclid'}
    ST={'green','john','daniel','chalmers','healey','clark','white','stoughton','first','second','third','fourth','fifth','sixth','wright','locust','oak','neil','state','randolph','prairie','elm','main','illinois','park','hill','church','william','charles','vine','griggs','high','cedar','birch','lynn','water','walnut','chester','birch','euclid','race'}
    nm=w[-1]
    if nm in ST: suf='St'
    if nm in AVE and nm not in ('euclid','race'): suf='Ave'
    if nm=='washington' and e['city']=='Champaign': suf='St'
    if nm=='elm' : suf='St'
    if nm=='gregory' and w[0] in 'ew' and e['city']=='Champaign': suf='Dr'
    return ' '.join([n]+[x.upper() if x in 'nsew' else x.capitalize() for x in w]+([suf] if suf else []))
KEEP_NEW={('Champaign',k) for k in ('601 s sixth','507 s second','303 s fifth','209 e armory','102 e healey','309 s first','501 s fifth','60 e green','66 e chester','105 e armory','305 w clark')}   # finished 2025-26, newer than the city layer and the footprint data; the manager's page says new building / multi-unit
GI=json.load(open('cache/master.json'))['gis']; PL=json.load(open('cand_places.json')); from common_key import key
out=[]; drop=[]; used=set()
def units(e):
    ug=[]   # University Group's 'units' field is a bedroom-type code (beds+1), not a unit count
    g=(e.get('gis') or {}).get('units')
    return (g or None),(ug[0] if ug else None)   # 0 in the layer means no count, not no flats (mixed-use buildings)
def est(e):
    f=e.get('fp') or {}; h=f.get('height'); fl=f.get('floors') or (max(1,round(h/3.2)) if h else 2)
    return round((f.get('area_m2') or 0)*fl*.8/75)
def firstp(e): return [s for s in e['src'] if s['src'] not in LEAD]
def site(s,mg):
    u=s.get('url') or ''
    if 'appfolio.com' not in u: return u or None     # a manager's AppFolio list is a rent source, not a building's website
    return {'JSJ Management':'https://www.jsjmanagement.com/','Smile Student Living':'https://www.smilestudentliving.com/availability','Weiner Companies':'https://www.weinercompanies.com/rental-search','Ramshaw':'https://ramshaw.com/','Royse + Brinkmeyer':'https://www.roysebrinkmeyer.com/properties','CPM':'https://www.cpm-apts.com/communities.html'}.get(mg,u)
MGR={'Fairlawn':'Smile Student Living'}
for nm,ad,ci,url,mg,keys,al in GROUPS:
    es=[by[c][k] for k in keys for c in (ci,) if k in by[c]]
    for e in es: used.add((ci,e['key']))
    for k in keys: used.add((ci,k))
    p=next((e for e in es if e.get('lat') and e['key']==(re.sub(r'[^a-z0-9 ]','',ad.lower()).rsplit(' ',1)[0])),None) or next((e for e in es if e.get('lat')),None)
    gg=[GI[k] for k in keys if ci=='Champaign' and k in GI]; g=sum(x['units'] for x in gg)
    if not p and gg: p=gg[0]
    if nm=='Prospect Pointe': p=None
    if not p or nm in ('Aspen Court Apartments',):
        q=next((x for x in PL if x['name'].startswith('Prospect Pointe Apartments')),None) if nm=='Prospect Pointe' else next((x for x in PL if x['name'].lower().startswith(nm.lower()[:12]) or key(x['address'])==key(ad)),None)
        if q: p=dict(lat=q['lat'],lng=q['lng'],d=q['dist_m'])
    if not p:
        import locate_lib; p=locate_lib.find(ad,ci)
    out.append(dict(name=nm,address=f'{ad}, {ci}, IL',city=ci,lat=p and p['lat'],lng=p and p['lng'],url=url,manager=mg,aliases=al,units=g or None,units_src='city apartment layer' if g else None,d=p and p.get('d'),members=keys,hold=None))
for nm,ad,keys in HOLD:
    es=[by['Champaign'][k] for k in keys if k in by['Champaign']]; gi=json.load(open('cache/master.json'))['gis'] if not globals().get('GI') else GI; GI=gi
    gg=[gi[k] for k in keys if k in gi]
    for k in keys: used.add(('Champaign',k))
    out.append(dict(name=nm,address=f'{ad}, Champaign, IL',city='Champaign',lat=gg[0]['lat'],lng=gg[0]['lng'],url=None,manager='',aliases=[],units=sum(x['units'] for x in gg),units_src='city apartment layer',d=None,members=keys,hold='no first-party page found: the building is only on listing sites'))
for e in L:
    ci=e['city'] or 'Champaign'; f=firstp(e)
    if (ci,e['key']) in used or not f: continue
    g,ug=units(e); d=e.get('d'); kinds={s.get('kind') for s in f}; why=None
    if (ci,e['key']) in KEEP_NEW: pass
    elif d is None: why='address not found in either city (house on a manager list)'
    elif d>CORE and not (ci=='Champaign' and (g or 0)>=12 and d<OUTER): why=f'{d} m out and not a named community'
    elif 'House' in kinds: why='manager lists it as a house'
    elif ci=='Champaign' and g is not None and g<5: why=f'{g} units in the city apartment layer (plex rule)'
    elif ci=='Champaign' and g is None:
        if est(e)<8: why=f'not in the city apartment layer; footprint estimate {est(e)} (plex rule)'
    elif ci=='Urbana':
        if est(e)<5: why=f'footprint estimate {est(e)} (plex rule)'
    used.add((ci,e['key']))
    if why: drop.append(dict(address=street(e),city=ci,d=d,reason=why,managers=sorted({s['src'] for s in f}),url=f[0].get('url'))); continue
    k=e['key']+('|U' if ci=='Urbana' else ''); nick=NICK.get(k) or NICK.get(e['key']) if ci!='Urbana' else NICK.get(k)
    st=street(e); s0=next((s for s in f if 'AppFolio' not in s['src']),f[0]); mg=s0['src'].replace(' (AppFolio)','')
    if mg=='Fairlawn': mg='Smile Student Living'
    out.append(dict(name=nick or st,address=f'{st}, {ci}, IL',city=ci,lat=e['lat'],lng=e['lng'],url=site(s0,mg),manager=mg,managers=sorted({s['src'] for s in f}),aliases=[st] if nick else [],units=g if g else ug,units_src='city apartment layer' if g else 'manager unit counts' if ug else f'footprint estimate {est(e)}',d=d,members=[e['key']],hold=None))
c=Counter(x['name'] for x in out)
for x in out:
    if c[x['name']]>1: x['name']+=' ('+x['city']+')'
if __name__=='__main__':
    URLS={'Parkside Apartments':'https://www.m2regroup.com/properties/parkside','Stone Ridge Square Apartments':'https://www.m2regroup.com/properties/stone-ridge-square','Crestview Apartments':'https://www.rentchampaignurbana.com/availability','Mapleview Apartments':'https://www.rentchampaignurbana.com/availability','112 E Green St':'https://www.112bankierapartments.com/','202 E John St':'https://www.202johnbankierapartments.com/','Skyline Tower':'https://www.519bankierapartments.com/','410 E Green St':'https://www.410bankierapartments.com/','Skyline West':'https://www.509bankierapartments.com/','406 E Green St':'https://www.406bankierapartments.com/','408 E Green St':'https://www.408bankierapartments.com/','309 Green':'https://www.americancampus.com/student-apartments/il/champaign/309-green','The Suites at Third':'https://www.americancampus.com/student-apartments/il/champaign/the-suites-at-3rd','The Tower at Third':'https://www.americancampus.com/student-apartments/il/champaign/tower-at-3rd'}
    for x in out:
        if x['name'] in URLS: x['url']=URLS[x['name']]
    for x in out:
        if x['name']=='Westbury Townhomes': x['units']=sum(v['units'] or 0 for v in json.load(open('cache/master.json'))['gis'].values() if 'Westbury Park' in v['names']); x['units_src']='city apartment layer (complex Westbury Park)'; x['aliases']=list(dict.fromkeys(x['aliases']+['Westbury Park']))
    # one manager page covers both street numbers ('601-603 E Clark'): one row, units of both
    for k,extra,nm in (('603 e clark','601 e clark','601-603 E Clark St'),('307 e healey','309 e healey','307-309 E Healey St'),('511 s elm','513 s elm','511-513 S Elm St'),('402 w church','408 w church','402-408 W Church St')):
        for x in out:
            if k in x['members'] and x['city']=='Champaign':
                n=[(GI.get(z) or {}).get('units') for z in (k,extra)]
                x.update(aliases=list(dict.fromkeys(x['aliases']+[x['name']])),name=nm,members=list(dict.fromkeys(x['members']+[extra])),units=sum(v or 0 for v in n) or None,units_src='city apartment layer'+('' if all(n) else ' (one of the two addresses has no count)'))
        out[:]=[x for x in out if x['members']!=[extra]]
    for x in out:
        if x['members']==['218 e gregory']: x.update(name='Arbor Apartments',units=192,units_src='city apartment layer (9 addresses named Arbor Apartments)',aliases=['218 E Gregory Dr','1111 S Third St'],members=['218 e gregory','1111 s third','1107 s third','1109 s third','1113 s third','1110 arbor','1112 arbor','212 e gregory','214 e gregory','216 e gregory'])
    OUT={'Countrybrook Apartments':'affordable housing with a waitlist and no printed rent on its own site; Elijah left it out 2026-12-15','808 W Springfield Ave':'converted house with about four flats: the manager price table has four rows (2+2) and its page photo is a small brick house (under the 5-unit rule)','209 E Armory Ave':'Illini Chabad: one faith community house of 31 students, two-person suites let by the bed (manager ad); same rule as the other faith houses; Elijah left it out 2026-12-15','Aspen Court Apartments':'tax-credit (LIHTC) housing with income limits and a full-time-student rule, stated on its own site','The Flats at The Venue CU':'short-term stays booked by the night (own site: Reserve Your Stay), not leased','The Chandlery':'one coliving house rented by the room, under the 5-unit rule','Uptown on Columbia':'loft condominiums, units sold one by one','Edge of Mall Apartments':'Section 8 senior housing (manager page: independent living, senior citizen residence)'}
    for x in [x for x in out if x['name'] in OUT]: out.remove(x); drop.append(dict(address=x['address'],city=x['city'],d=x.get('d'),reason=x['name']+': '+OUT[x['name']],managers=[x['manager']],url=x['url']))
    for x in [x for x in out if (x['units'] or 9)<5]: out.remove(x); drop.append(dict(address=x['address'],city=x['city'],d=x.get('d'),reason=f"{x['units']} units in the city apartment layer (plex rule)",managers=[x['manager']],url=x['url']))
    GEO={'1032 E Kerr Ave':(40.122139,-88.195676),'1204 S Lincoln Ave':(40.102692,-88.219084),'705 E Colorado Ave':(40.094639,-88.198513),'1005 E Colorado Ave':(40.09451,-88.19567),'809 W Stoughton St':(40.11315,-88.21795),'808 W Springfield Ave':(40.113,-88.21807)}   # US Census geocoder, moved to the footprint where one fits
    for x in out:
        for a,(la,ln) in GEO.items():
            if x['address'].startswith(a): x['lat'],x['lng']=la,ln
        u={'1005 E Colorado Ave':'footprint estimate 12','809 W Stoughton St':'footprint estimate 6'}.get(x['name'])
        if u: x['units_src']=u
    AL={'the foundry':['The Linc','One North','One Illinois'],'the forge on lincoln':['One South'],'sterling on first':['The Place at 117'],'202 e john st':['The Alcove'],'305 n lincoln ave':['Lincoln Place Apartments','lincolnplace apts'],'700 s gregory ave':['Gregory Place East','700 S Gregory St'],'701 s gregory ave':['Gregory Place West','701 S Gregory','701 S Gregory St'],'the whitney':['The Pointe at U of I','The Pointe'],'yugo urbana illinois':['Gather Illinois'],'the tower at third':['Presidential Tower'],'copper view apartments':['Parkland Point'],'campus center':['JSM Campus Center','601 S Sixth St','601 S Sixth Street'],'409 w green st':['Lofts on Green'],
        # review list of reddit_aliases.py, each confirmed by the thread, the building's address or its own site
        '309 green':['309 Green Street Apartment','309 East Green Street'],'bromley hall':['Bromley'],'presby hall':['Presby'],'newman hall':['Newman'],'the village at colbert park':['The Village at Colbert'],'the rive champaign':['212 E Green','212 East Green Street'],'60 e green st':['60 East Green Street'],'305 e green st':['305 Green'],'pacifica on green':['POG'],'907 s third st':['907 S Third Street'],'hendrick house':['Hendrick Hall'],'507 s second st':['507 Second','507 Second Street'],'606 e stoughton st':['606 East Stoughton'],'stonegate village':['Stonegate'],'307 e armory ave':['307 E Armory'],'capstone quarters':['Capstone'],'green street towers':['616 E Green Street'],'yugo champaign south 3rd lofts':['Yugo South Third Lofts','Yugo S Third Apartments'],'909 s first st':['909 S 1st St'],'903 s first st':['903 S 1st St'],'maywood apartments':['51 E John St','51 E John Street'],'54 e john st':['54 E John Street'],'queen anne apartments':['803 W Illinois St','803 West Illinois St'],'105 n busey ave':['105 N Busey'],'809 w nevada ave':['809 W Nevada'],'48 e john st':['48 E John'],'52 e armory ave':['52 E Armory'],'511 w nevada ave':['511 W Nevada'],'501 e university ave':['501 University Ave'],'610 e springfield ave':['610 E Springfield'],'509 bash ct':['509 Bash Court'],'515 bash ct':['515 Bash'],'1005 s first st':['1005 S First Street'],'302 s second st':['302 S Second Street'],'310 e chalmers st':['310 Chalmers']}
    miss=[k for k in AL if k not in {x['name'].lower() for x in out}]
    if miss: print('ALIAS WITHOUT A BUILDING',miss)
    for x in out: x['aliases']=list(dict.fromkeys(x['aliases']+AL.get(x['name'].lower(),[])))
    for x in out:
        if x['name']=='506 W White St': x['url']='https://moissonproperties.managebuilding.com/Resident/public/rentals'   # the site link "copy-of-506-w-white" opens 606 W Healey; the manager portal does list 506 W White #3
    drop.append(dict(address='1901 Karen Ct',city='Champaign',d=None,reason='12 units, Ramshaw (AppFolio list), about 5 km out and not a named community',managers=['Ramshaw'],url=None))
    for a,u in (('205 E Green St',8),('207-209 E Green St',22)): drop.append(dict(address=a,city='Champaign',d=None,reason=f'{u} units in the city layer, but on the Hub Champaign Green Street site (south side of Green, 2nd to 3rd; ground broken fall 2025) and no manager lists it now',managers=[],url=None))
    drop.append(dict(address='4503 Legends Dr',city='Champaign',d=None,reason='The Landing at Legends: far out, one Reddit mention only (QUESTIONS.md)',managers=['Regency Multifamily'],url='https://www.thelandingatlegends.com/'))
    json.dump(out,open('cache/manual_full.json','w'),indent=1); json.dump(drop,open('plex_dropped.json','w'),indent=1)
    json.dump([dict(name=x['name'],address=x['address'],lat=x['lat'],lng=x['lng'],type='apartment',url=x['url'],sources=['manager_site' if x['url'] else 'city_apartment_layer']) for x in out],open('cand_manual.json','w'),indent=1)
    print(len(out),'kept',len(drop),'dropped'); print(Counter(x['manager'] or '-' for x in out).most_common(30)); print(Counter(re.sub(r'\d+','#',x['reason'])[:50] for x in drop).most_common(12))
    print('no position:',[x['name'] for x in out if not x['lat']]); print([ (x['address'],x['city'],x['reason']) for x in drop if x['d'] and x['d']<2000 and 'estimate' in x['reason']])
    LD=[(e.get('d'),e['address'][:30],e['src'][0]['name'][:30],(e.get('gis')or{}).get('units')) for e in L if not firstp(e) and (e['city'] or 'Champaign',e['key']) not in used]; LD.sort(key=lambda x:x[0] or 0); print(len(LD)); print(LD)
