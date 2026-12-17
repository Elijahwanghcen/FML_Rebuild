"""Hand decisions for every ranked row (roster_ranked.json) -> resolutions.json. Keep list is explicit; everything else is
rejected with a class reason. Re-run after any re-merge."""
import json,re
R=json.load(open('roster_ranked.json'))
NOSRC='No own site, manager page or portal found, so no rent, layouts or amenities can be shown yet'
BOT='Its own site answers automated visits with a bot check, so nothing was read; needs a person to look (QUESTIONS.md item 1)'
NEAR="Address near miss, needs Elijah's yes (QUESTIONS.md item 14). Its own site also refuses automated visits, so no rent or plans were read"
EMPTY='Own or manager page found, but it shows no rent and no floor plans'
# name -> overrides. h=publish_hold
K={ 'Waterford Point':dict(w='https://www.waterfordpoint.us/',t=1),'Alameda West':dict(w='https://www.alameda-west.com/',al=['Almeda West','Soleste Alameda'],rm=['Sole'],t=1),
'Lapis':dict(w='https://www.livelapis.com/'),'The One at University City':dict(w='https://www.theoneatuc.com/',al=['University Bridge Residences']),
'109 Tower':dict(w='https://www.109tower.com/'),'Terrazul':dict(w='https://terrazulmiami.com/'),'4th Street Commons':dict(w='https://www.4thstreetcommons.com/'),
'Identity Miami':dict(w='https://www.liveatidentity.com/'),'Advenir at University Park':dict(loa='10495 SW 14th Ter, Miami, FL',w='https://www.advenirliving.com/universitypark'),
'Sweetwater House':dict(w='https://sweetwaterhouse.com/'),
'10725 SW 3rd St':dict(h=NOSRC,al=['10715 SW 3rd St','10720 SW 2nd St','10710 SW 2nd St']),'10874 SW 2nd St':dict(h=NOSRC,al=['10824 SW 2nd St']),
'11491 NW 2nd St':dict(h=NOSRC,al=['11695 NW 2nd St']),'Legacy Palm Isle':dict(w='http://legacypalmisle.com/'),
'7 West':dict(w='https://www.7westdoral.com/',al=['7 West Apartments','Sundance Village Apartments']),
'International Club Apartments':dict(loa='1900 SW 122nd Ave, Miami, FL 33175',w='https://internationalclubapt.prospectportal.com/'),'Lago Club':dict(loa='12375 SW 18th St, Miami, FL 33175',w='https://lagoclubapartments.prospectportal.com/'),
'Vista Del Lago IV':dict(h=NOSRC),'Summer Grove Apartments':dict(h=NOSRC),'Coral Haven Apartments':dict(w='https://www.coralhavenapts.com/'),
'Town Park Apartments':dict(h=NOSRC),'Coral Park Apartments':dict(h=NOSRC),'Paraiso at Fountain Square':dict(w='http://www.paraisoatfountainsquare.com/'),
'Green Briar West Apartments':dict(w='https://www.rentgreenbriarwest.com/'),'Westbrooke Gardens':dict(h=NOSRC),'Westwood Apartments':dict(w='https://pmiflorida.com/property/westwood/'),
'Concord Garden Apartments':dict(h=NOSRC),'Springtree Apartments':dict(w='https://pmiflorida.com/property/springtree/'),'Casa Luna Apartments':dict(h='Its site casalunaapts.com does not resolve, so no rent, layouts or amenities can be shown yet',w='http://casalunaapts.com/'),
'Apartamentos Asturias Court':dict(h=NOSRC),'Apartamentos Las Palmas':dict(h=NOSRC),'Blue Riviera Apartments':dict(h=NOSRC),
'Fontainebleau Milton Apartments':dict(loa='9517 Fontainebleau Blvd, Miami, FL 33172',w='https://fontainebleaumiltonapartments.prospectportal.com/',rm=['Condomio Milton']),
'Doral View':dict(w='https://www.doralviewapts.com/',al=['Doral View Phase 2'],rm=['Town Apartments']),'Art 88':dict(loa='8855 Fontainebleau Blvd, Miami, FL 33172',w='https://art88.trionliving.com/'),
'275 Fontaine Parc':dict(w='https://www.harborgroupmanagement.com/apartments/fl/miami/275-fontaine-parc/'),'The Birchwoods':dict(h=NOSRC),
'Midway Point Apartments':dict(h=NOSRC),'Casero':dict(w='https://caseroapartments.com/'),'Upland Park':dict(w='https://www.uplandparkapts.com/'),'Atala Apartments':dict(w='https://atalamiami.com/'),
# 5-8.5 km: own site names FIU, or listed in the FIU directory
'Giovanna Apartments':dict(h=EMPTY,w='https://www.thebefelergroup.com/portfolio/giovanna-apartments'),'The Flagler':dict(h='Manager page shows $1,450-1,950 for 1-3 bedrooms, but its footer says 2019 and no unit is listed, so the rent looks outdated (QUESTIONS.md item 9)',w='https://www.burke4rent.com/property/beekman-first-holdings-llc-260',rm=['Beekman First Holdings LLC (260)']),'Royal Palms':dict(w='https://royalpalmsapt.prospectportal.com/'),
'Iberia Plaza Apartments':dict(w='https://www.southmiamirentals.com/doral-and-brickell-west.html'),'The Trail Lofts':dict(h=EMPTY,w='https://www.thetraillofts.com/'),
'MiLine Miami':dict(w='https://www.milinemiami.com/'),'AMLI 8800':dict(w='https://www.amli.com/apartments/southeast-florida/doral-apartments/amli-8800'),
'Céntrico by Windsor':dict(w='https://www.windsorcommunities.com/properties/centrico-by-windsor/'),'Doral West Apartment Homes':dict(c='Doral West',w='https://www.doralwestaptsfl.com/'),
'Four Quarters':dict(w='https://www.fourquartersapts.com/'),'Valencia at Doral':dict(w='http://www.valenciaatdoral.com/')}
A={'Grove Station Tower':'Residences at Grove Station','JOYA Apartments':'AMLI Joya','Palmera Apartments South':'Palmera Apartments','Altis Kendall Square':'Altis at Kendall Square','Town Apartments':'Doral View','Advenir At University Park':'Advenir at University Park','Doral View Fontainebleau':'Doral View','Milton Apartment':'Fontainebleau Milton Apartments','Robert house':'Springtree Apartments','Bh Miami':'Beverly Hills Apartments','Mirador at Doral':'Mirador at Doral by Windsor Apartments','The Dori Doral':'The Dori Apartments','Doral 4200':'The Point at Doral',"Beto’s🕺🏽":None}
HOTEL={'Seventeen Gables The Residences':'For-sale residences (price range $600k-$1M+ on its page), not a rental','Urban Villas n Vines':'Short-term stays (hotel-like), not a long-term rental community'}
SUB={'Gibson Plaza Apartments':'Affordable senior housing (62+), managed by PMI: restricted','The Solaire at Las Palmas Village':'Independent senior living (55+/senior community), restricted','Palmer House':'62+ and subsidized','Sweetwater Voa Elderly Housing':'Elderly, subsidized (Sweetwater Towers)','Villa Hermosa Apartments':'Income-restricted (housing credits)','Los Robles Apartment':'Elderly, subsidized',
"Li'l Abner Apartments II":'Affordable and workforce housing (CREI)','Lil Abner II apartments':'Affordable and workforce housing (CREI)','Post Master Apartments':'Income-restricted (Shimberg list)','Gran Via Apartments':'Elderly, subsidized (county)',
'Doral Terrace':'184 of 256 units income-restricted (Shimberg list); see QUESTIONS.md','Overture Doral':'55+ community','The Contemporary':'62+ independent living','Senator Villas':'County public housing','Burt Road Condo Elevator Line':'Special-population housing (Phoenix Manor)'}
PIN=re.compile(r"house\b|casa|home\b|hogar|\bplace$|kike|uñas|maimai|tontoniga|pigeon|alain|mariluz|jazmin|beto|dph|bucari|\bspot\b|apart$|residencial|sueños|semillas|sevillas|expo$|oasis$|contempo$",re.I)
NOT=re.compile(r"university\b.*(campus|international)|^FIU|graham center|hillel|insurance|university towers|university apartments|doral academy|realt|renters warehouse|mall|millennia|dj |guard house|pool",re.I)
CONDO=re.compile(r"condo|townho|village|villa|club|flagler heritage|tower|lake|point|court|jardins|trace|green|landings|canarias|urbana|costa|gardens|estates|paseo|chateau|sand castles|fairway|horizon|brisas|arboleda|parkwood|fountain|century|terra|grove|park|visions|springs|sandalwood|dolphin|blue grotto|ramblas|toscana|bello|shelby|provident|doral cay|oakview|madrid|granada|milam|biarritz|sonoma|vistas|enclave|contempo|tawers|boca west",re.I)
R_AL={'The One at University City':['The One','TheOne'],'109 Tower':['109','109 Towers'],'Lapis':['Live Lapis','Lapiz'],'4th Street Commons':['4th','4th st commons'],
'Identity Miami':['ID building','Identity','Identity Student Tower'],'Advenir at University Park':['Advenir','Vista Verde at Westchester','Vista Verde'],'Sweetwater House':['sweetwaterhouse.com']}
# WIDE 2026-12-16 wave 1 (Elijah): market-rate rental communities with a manager or own site, up to 8.5 km; no FIU tie needed
W1R='Wave 1 (Elijah 2026-12-16): market-rate rental community with its own site or manager; FIU tie no longer needed'
W1={
 'Mirador at Doral by Windsor Apartments':dict(w='https://www.windsorcommunities.com/properties/mirador-at-doral-by-windsor/', al=['Mirador at Doral'], r=W1R),
 'Sanctuary Doral':dict(w='https://avantiresidential.com/property/sanctuary-doral/', r=W1R),
 'Beverly Hills Apartments':dict(w='http://www.bhmiami.com/', al=['BH Miami', 'Bh Miami'], r=W1R, h=EMPTY),
 'Ludlam Plaza Apartments':dict(w='https://pmiflorida.com/property/ludlam-plaza/', r=W1R),
 'Camden Doral Apartments':dict(w='https://www.camdenliving.com/apartments/doral-fl/camden-doral', r=W1R),
 'Camden Doral Villas Apartment Townhomes':dict(w='https://www.camdenliving.com/apartments/doral-fl/camden-doral-villas', r=W1R),
 'Leksa at CityPlace':dict(w='http://www.leksaatcityplace.com/', r=W1R),
 'The Flats at CityPlace':dict(w='https://www.harborgroupmanagement.com/apartments/fl/doral/the-flats', r=W1R),
 'Windsor at Doral':dict(w='https://www.windsorcommunities.com/properties/windsor-at-doral/', r=W1R),
 'Sherwood West Apartments':dict(w='http://www.sherwoodwestapartments.com/', r=W1R, h=EMPTY),
 'Legacy Harbour Key':dict(w='https://www.legacyresidential.com/communities/legacyharbourkey/', r=W1R),
 'Legacy at the Palms':dict(w='http://legacyatthepalms.com/', r=W1R),
 'Legacy Nob Hill':dict(w='http://legacynobhill.com/', r=W1R),
 'Palms of Doral':dict(w='https://www.palmsofdoral.com/', r=W1R),
 'The Dori Apartments':dict(w='https://thedoridoral.com/', al=['The Dori Doral'], r=W1R),
 'Wellington Manor Apartments':dict(w='http://www.wellingtonmanorapt.com/', r=W1R, h=EMPTY),
 'The Landmark South':dict(w='http://www.thelandmarksouth.com/', r=W1R),
 'District West Gables':dict(c='Solena West Miami',w='https://www.solenawestmiami.com/', al=['District West Gables'], r=W1R),
 'Windsor Ludlam Trail Apartments':dict(w='https://www.windsorludlamtrail.com/', r=W1R),
 'Athena and TP Apartments':dict(w='https://www.pmiflorida.com/properties/athena-and-tp-apartments/', r=W1R),
 'Cordoba':dict(w='https://cordobadoralapts.com/', r=W1R),
 'Advenir at Ludlam Trail':dict(w='https://www.advenirliving.com/ludlamtrail/', r=W1R),
 'The Point at Doral':dict(w='https://www.thepointatdoral.com/', al=['Doral 4200'], r=W1R),
 'The Point at Lakeside':dict(w='https://www.thepointatlakeside.com/', r=W1R),
 'Sunset Gardens':dict(w='https://www.livesunsetgardens.com/', r=W1R),
 'The Manor at City Place':dict(w='https://www.manoratcityplace.com/', r=W1R),
 'LaVida Apartments':dict(w='https://www.rentlavida.com/', r=W1R),
 'Palma Downtown Doral':dict(w='https://www.thepalmadoral.com/', r=W1R),
 'Gran Vista at Doral':dict(w='http://www.granvistadoral.com/', r=W1R),
 'Cherry Grove Village':dict(w='https://cherrygrovevillage.prospectportal.com/', r=W1R),
}
K.update(W1)
W2R='Wave 2 (Elijah 2026-12-16): market-rate rental community 8.5-16 km out with its own site or manager'
W2={
 'Club Prado':dict(w='https://www.clubprado.com/', r=W2R),
 'Flagler Park Apartments':dict(w='https://www.pmiflorida.com/properties/flagler-park-apartments/', r=W2R),
 'Legacy at Dadeland':dict(w='http://legacyatdadeland.com/', r=W2R),
 'The Atlantic Doral':dict(w='https://www.apartmentsindoralfl.com/', r=W2R),
 'Dadeland Cove Apartments':dict(w='http://dadelandcove.managebuilding.com/', r=W2R),
 'AMLI Joya':dict(w='https://www.amli.com/apartments/southeast-florida/dadeland-apartments/amli-joya', r=W2R),
 'Soleste Blue Lagoon':dict(w='https://www.solestebluelagoon.com/', r=W2R),
 'AMLI Dadeland':dict(w='https://www.amli.com/apartments/southeast-florida/dadeland-apartments/amli-dadeland', r=W2R),
 'Sunset Way Apartments':dict(w='https://www.harborgroupmanagement.com/apartments/fl/miami/sunset-way', r=W2R),
 'Imperial At Kendall':dict(w='http://www.imperialatkendall.com/', r=W2R),
 'The Palmer Dadeland Apartments':dict(w='https://www.thepalmerdadeland.com/', r=W2R),
 'Pearl Dadeland':dict(w='https://www.pearldadeland.com/', r=W2R),
 'Altis Grand Kendall Apartments':dict(w='https://www.altisgrandkendall.com/', r=W2R),
 'SOMI Townhomes':dict(w='http://somitownhomes.com/', r=W2R),
 'Waterford Landing':dict(w='https://www.waterfordlanding.us/', r=W2R),
 'Vesada':dict(w='https://www.vesadadoral.com/', r=W2R),
 'Palmera Apartments':dict(w='https://palmeradoral.com/', r=W2R),
 'Marcia Gardens Apartments in Miami':dict(w='https://marciagardens.com/', r=W2R),
 'Legacy Lakeside':dict(w='http://legacylakeside.com/', r=W2R),
 'Colony At Dadeland Apartments':dict(w='https://thecolony.prospectportal.com/', r=W2R),
 'Green House at Dadeland Apartments':dict(w='http://www.greenhousedadeland.com/', r=W2R),
 'Motion at Dadeland':dict(w='https://motionatdadeland.com/', r=W2R),
 'The Cloisters Miami':dict(w='https://www.thecloistersmiami.com/', r=W2R),
 '800 Capri':dict(w='http://800capri.com/', r=W2R),
 'Palmetto Place':dict(w='https://www.palmettoplaceapts.com/', r=W2R),
 'Bell Kendall West':dict(w='https://www.bellkendallwest.com/', r=W2R),
 'HYVE Dadeland':dict(w='https://www.hyvedadeland.com/', r=W2R),
 'Kendall House Apartments':dict(w='http://www.kendallhouseapartments.com/', r=W2R),
 'Jade Gardens Apartments':dict(w='https://www.pmiflorida.com/properties/jade-gardens-apartments/', r=W2R),
 'Century Town Center Apartments':dict(w='https://www.ctcliving.com/', r=W2R),
 'Crest at Pinecrest Apartments':dict(w='https://crestmiami.com/', r=W2R),
 'Red Road Apartments':dict(w='https://www.pmiflorida.com/properties/red-road-apartments/', r=W2R),
 'Grand at Doral':dict(w='https://www.grandatdoral.com/', r=W2R),
 'Legacy at Pinecrest':dict(w='http://legacyatpinecrest.com/', r=W2R),
 'Gardens of Pinecrest Apartments':dict(w='http://www.gardensofpinecrestapartments.com/', r=W2R),
 'Avalon South Miami':dict(w='https://www.avaloncommunities.com/florida/miami-apartments/avalon-south-miami', r=W2R),
 'Pine Park Villas':dict(w='http://www.pineparkvillas.com/', r=W2R),
 '701 Valencia Luxury Rental Apartments':dict(w='https://www.701valencia.com/', r=W2R),
 'Altis at Kendall Square':dict(w='http://altiskendallsquare.com/', r=W2R),
 'Fairway Apartments':dict(w='https://pmiflorida.com/property/fairway/', r=W2R),
 'Villa Majorca':dict(w='http://villamajorcagables.com/', r=W2R),
 'Gables Grand Plaza Apartments':dict(w='https://www.gablesgrandplazaapartments.com/', r=W2R),
 'Alexan Roxy':dict(w='https://alexanroxy.com/', r=W2R),
 'Regency Parc':dict(w='http://www.regencyparccoralgables.com/', r=W2R),
 'The Henry':dict(w='https://www.henrycoralgables.com/', r=W2R),
 'Saratoga Springs Apartments':dict(w='http://pmiflorida.com/property/saratoga/', r=W2R),
 'Alexan Kendall':dict(w='https://alexankendallapartments.com/', r=W2R),
 'The Plaza Coral Gables':dict(w='https://www.theplazacoralgables.com/', r=W2R),
 'Metro Grande III Apartment Homes':dict(w='https://www.rentatmetrogrande.com/', r=W2R),
 'Gables Galiano':dict(w='https://gablesgaliano.com/', r=W2R),
 'The Residences at Merrick Park Luxury Apartments':dict(w='https://www.apartmentsincoralgablesfl.com/', r=W2R),
 'The Reserve at The Plaza':dict(w='https://www.thereserveattheplaza.com/', r=W2R),
 'Avalon Kendall':dict(w='https://www.avaloncommunities.com/florida/miami-apartments/avalon-kendall', r=W2R),
 'Lago Paradiso at the Hammocks':dict(w='https://www.alapts.com/apartments/fl/miami/lago-paradiso-at-the-hammocks', r=W2R),
 '1700 Building':dict(w='https://pmiflorida.com/property/1700-building/', r=W2R),
 'Berkshire Coral Gables Apartments':dict(w='https://berkshirecoralgables.com/', r=W2R),
 'Gables 37 Grand':dict(w='https://gables37grand.prospectportal.com/', r=W2R),
 'Cortland at the Hammocks':dict(w='https://cortland.com/apartments/cortland-at-the-hammocks/', r=W2R),
 'Blume Coral Gables':dict(w='https://www.blumeliving.com/', r=W2R),
 'Ecco Lofts':dict(w='http://www.eccolofts.com/', r=W2R),
 'Pura Vida Hialeah':dict(w='https://www.puravidahialeah.com/', r=W2R),
 'Paradise Apartments':dict(w='https://www.pmiflorida.com/properties/paradise-apartments/', r=W2R),
 'The Point at Coral Gables':dict(w='https://www.thepointatcoralgables.com/', r=W2R),
 'Plaza Gardenia Apartments':dict(w='https://plazagardenia.com/', r=W2R),
 'Modera Douglas Station':dict(w='https://www.moderadouglasstation.com/', r=W2R),
 'Cascades at the Hammocks':dict(w='https://www.cascadesatthehammocks.com/', r=W2R),
 'The Mile at Coral Gables':dict(w='https://www.livethemile.com/', r=W2R),
 'Cascade Link at Douglas':dict(w='https://www.cascadeatlink.com/', r=W2R),
 'Platform 3750':dict(w='https://www.platform3750.com/', r=W2R),
 'Vista Lago at the Hammocks':dict(w='https://www.rentvistalago.com/', r=W2R),
 'Casa Azzura':dict(w='https://www.azzuramiami.com/', r=W2R),
 'The Upland at Hialeah- Luxury Apartments':dict(w='http://www.theuplandliving.com/', r=W2R),
 'MB Station':dict(w='https://www.mbstationmiami.com/', r=W2R),
 'Legacy Las Palmas':dict(w='https://www.legacyresidential.com/communities/legacylaspalmas/', r=W2R),
 'Alture Westland':dict(w='https://www.alturewestland.com/', r=W2R),
 'Las Terrazas Hialeah':dict(w='https://www.lasterrazashialeah.com/', r=W2R),
 'Zoi House Grove':dict(w='https://www.zoihousegrove.com/', r=W2R),
 'Legacy at Hialeah':dict(w='http://legacyathialeah.com/', r=W2R),
 'Grove Central Residences':dict(w='https://www.grovecentralresidences.com/', r=W2R),
 'Residences at Grove Station':dict(w='https://www.grovestationtower.com/', r=W2R),
 'Legacy Coral Palms':dict(w='http://legacycoralpalms.com/', r=W2R),
 'Flamingo Village':dict(w='https://flamingovillage.com/', r=W2R),
 'Legacy Meadowgreen':dict(w='http://legacymeadowgreen.com/', r=W2R),
 'Westland 49 Apartments':dict(w='https://westland49apartments.prospectportal.com/', r=W2R),
 'Legacy Villa Vicenza':dict(w='http://legacyvillavicenza.com/', r=W2R),
 'Les Monttellier Apartments':dict(w='http://www.lesmonttellierapartments.com/', r=W2R),
 'Legacy Amanda Palms':dict(w='http://legacyamandapalms.com/', r=W2R),
 'Aciano Hialeah':dict(w='https://www.liveaciano.com/', r=W2R),
 'Todel Apartment Rentals':dict(w='http://todelapartmentrentals.com/', r=W2R),
 'Sofia Coral Gables Apartments':dict(w='https://www.sofiacoralgables.com/', r=W2R),
}
K.update(W2)
import os as _os
W2H=json.load(open('w2_holds.json')) if _os.path.exists('w2_holds.json') else []   # wave-2 names whose own site gave no plans or rent on 2026-12-16 (refresh_listings)
for _n in W2H:
    if _n in K: K[_n]['h']=EMPTY
for n,v in R_AL.items(): K[n]['al']=K[n].get('al',[])+v
out=[];used=set();nk=0
for b in R:
    n=b['canonical_name'];d=b['dist_campus_m']
    if n in K and n in used: continue      # second row with the same name: apply_resolutions merges it by slug
    if n in K:
        used.add(n);k=K[n];r=dict(original_name=n,status='KEEP',canonical_name=k.get('c',n),reason=k['r'] if isinstance(k.get('r'),str) else ('FIU core or <=5 km rental with a real owner/manager' if d<=5000 else ('Beyond 5 km; an FIU student recommends it on Reddit' if K[n].get('t') else 'Beyond 5 km; kept because its own site or the FIU directory ties it to FIU')))
        if 'w' in k: r['website_url']=k['w']
        elif 'h' in k: r['website_url']=None
        if 'h' in k: r['publish_hold']=k['h']
        if 'al' in k: r['aliases_add']=k['al']
        if 'loa' in k: r['leasing_office_address']=k['loa']      # the number the site prints; same place (Elijah, 2026-12-15)
        r['aliases_remove']=k.get('rm',[]); nk+=1
    elif A.get(n): r=dict(original_name=n,status='ALIAS_TO',alias_to=A[n],reason='Same property')
    else:
        if n in HOTEL: why=HOTEL[n]; e='not_rental'
        elif n in SUB: why=SUB[n]; e='restricted_housing'
        elif NOT.search(n): why='Not a rental community (university housing/building, office or other business)'; e='not_rental'
        elif b.get('website') and 'fiuapartments' in b['website']: why='Dead site (hosting placeholder) pinned at Advenir'; e='not_rental'
        elif n=='Renedo Apartments': why='Name belongs to 6537 W Flagler St, 7.3 km out with no FIU evidence; the 8500 SW 8th St pin has no multifamily parcel'; e='out_of_scope'
        elif d>5000 and not CONDO.search(n): why='Beyond 5 km with no FIU evidence (own site, FIU directory or Reddit)'; e='out_of_scope'
        elif b.get('website') and d>5000: why='Beyond 5 km with no FIU evidence (own site, FIU directory or Reddit)'; e='out_of_scope'
        elif CONDO.search(n): why='Individually owned condo/townhome community; no manager or local rental source found'; e='condo_hoa'
        elif PIN.search(n) or not b.get('website'): why='Personal map pin, single unit or unsourced small building'; e='single_unit'
        else: why='No evidence it is a rental community'; e='not_rental'
        r=dict(original_name=n,status='REJECT_PROPERTY_ROW',entity_type=e,reason=why)
    out.append(r)
json.dump({'resolutions':out},open('resolutions.json','w'),indent=1,ensure_ascii=False)
from collections import Counter
print('kept',nk,'missing',[k for k in K if k not in used]); print(Counter(r.get('entity_type',r['status']) for r in out))
for r in out:
    if r.get('entity_type') in('not_rental','single_unit','restricted_housing'): print(r['entity_type'],'|',r['original_name'],'|',r['reason'][:60])
