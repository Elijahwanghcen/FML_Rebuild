"""Hand-verified source pins (2026-12-15). Re-run after enrich_listings. Writes locked rows into listing_config.json."""
import json,hashlib
F='/Users/elijahwangchen/FML_rebuild/data/fiu/'
R={b['canonical_name']:b for b in json.load(open(F+'roster_enrich.json'))}
from sys import path; path.insert(0,F+'../../aggregator')
from enrich_site import slugify
D=lambda p,**k:dict({'pattern':p},**k)
P=[('Lapis','wp_floorplan_cpt','https://livelapis.com/floor-plans/',{}),
# answer plain scripts with 403: one clean browser load per refresh, stop at any bot check (Elijah, 2026-12-15)
('Royal Palms', 'entrata_fp_grid', 'https://royalpalmsapt.prospectportal.com/miami/royal-palms-apartments/conventional/', {}),
('International Club Apartments', 'entrata_fp_grid', 'https://internationalclubapt.prospectportal.com/miami/international-club-apartments/conventional/', {}),
('Lago Club', 'entrata_fp_grid', 'https://lagoclubapartments.prospectportal.com/miami/lago-club-apartments/conventional/', {}),
('Fontainebleau Milton Apartments', 'entrata_fp_grid', 'https://fontainebleaumiltonapartments.prospectportal.com/miami/fontainebleau-milton-apartments/conventional/', {}),
('Advenir at University Park', 'entrata_fp_cards', 'https://www.advenirliving.com/universitypark/miami/advenir-at-university-park/conventional/', {'clean_render': True}),
('Art 88', 'rentcafe_cards_clean', 'https://art88.trionliving.com/floorplans', {}),
('Alameda West', 'rentcafe_cards_clean', 'https://www.alameda-west.com/floorplans', {}),
('Waterford Point','floorplan_tiles','https://www.waterfordpoint.us/floorplans',{}),
('Terrazul','wp_floorplan_cpt','https://terrazulmiami.com/floor-plans/',{}),
('Identity Miami','entrata_pp','https://entrata.liveatidentity.com/miami/identity-miami/student/',{}),
('7 West','knock_doorway','https://www.7westdoral.com/apartments/fl/west-miami/floor-plans',{'property_id':'2024073'}),
('275 Fontaine Parc','knock_doorway','https://www.harborgroupmanagement.com/apartments/fl/miami/275-fontaine-parc/floor-plans',{'property_id':'2014551'}),
('AMLI 8800','amli_floorplans','https://www.amli.com/apartments/southeast-florida/doral-apartments/amli-8800/floorplans',{'amli_property_id':89414,'property_id':'XVbO0xAAACIAP5fF'}),
('Céntrico by Windsor','sightmap','https://www.windsorcommunities.com/properties/centrico-by-windsor/floorplans/',{'api_url':'https://sightmap.com/app/api/v1/yzvgx79ywln/sightmaps/80838'}),
('Legacy Palm Isle','text_rows','http://legacypalmisle.com/',{'patterns':[D(r'Beds: (?P<beds>\d) \(img: Baths\) Baths: (?P<baths>[\d.]+) \(img: SQFT\) SQFT: (?P<sqft>[\d,]+) \(img: Rent\) Rent: \$(?P<price>[\d,]+) - \$(?P<price_hi>[\d,]+) \d+ Unit\(s\) Available \(img: (?P<name>[^)]+)\)')],'note':'plan rent'}),
('Doral View','text_rows','https://www.doralviewapts.com/residences.html',{'jsonld_merge':True,'note':'plan Starting at rent','patterns':[D(r'(?P<name>Design (?P<beds>\d)\w+ \w) Starting at \$(?P<price>[\d,]+) (?P<sqft>[\d,]+) Sq\. Ft\.')]}),
('Four Quarters','text_rows','https://www.fourquartersapts.com/residences.html',{'note':'plan Starting at rent','patterns':[D(r'One Bedroom Floor Plans (?P<name>[\w ]+?) Starting at \$(?P<price>[\d,]+) (?P<sqft>[\d,]+) Sq',beds='1'),D(r'Two Bedroom Floor Plans (?P<name>[\w ]+?) Starting at \$(?P<price>[\d,]+) (?P<sqft>[\d,]+) Sq',beds='2')]}),
('Sweetwater House','text_rows','https://sweetwaterhouse.com/frequently-asked-questions/',{'no_page_images':True,'note':'price per bedroom, 12-month lease','patterns':[D(r'price per bedroom is \$(?P<price>[\d,]+) per month',beds='4',baths='4',label='4 Bedroom / 4 Bath')]}),
('Westwood Apartments','resman_portal','https://pmiflorida.myresman.com/Portal/Applicants/Availability?a=1536&p=1615ac85-3168-475b-bb10-7915eb9276eb',{'no_page_images':True}),
('Springtree Apartments','resman_portal','https://pmiflorida.myresman.com/Portal/Applicants/Availability?a=1536&p=871a1d0e-7e9f-434e-ba9f-eef4de9a62b6',{'no_page_images':True}),
('Iberia Plaza Apartments','text_rows','https://www.southmiamirentals.com/doral-and-brickell-west-avail.html',{'fetch':'render','section':['Iberia Plaza Apartments 525','Brickell West Area'],'note':'rent by bed type','patterns':[D(r'(?P<beds>\d) Bedroom ?/ ?(?P<baths>\d) Bath \$(?P<price>[\d,]+)',label='{beds} Bedroom / {baths} Bath')]}),
# WIDE wave 1 (2026-12-16): live-tested with locked_scrape.scrape_property; plans on page, rents not printed unless noted
('Ludlam Plaza Apartments','resman_portal','https://pmiflorida.myresman.com/Portal/Applicants/Availability?a=1536&p=9c5ae41c-18e8-4c8c-ab16-9e5bccaf6807',{'no_page_images':True}),
('Athena and TP Apartments','resman_portal','https://pmiflorida.myresman.com/Portal/Applicants/Availability?a=1536&p=94727b78-4323-420a-8089-3df84714e4dd',{'no_page_images':True,'note':'PMI lists a second availability page for this property (p=fa2d08d3-...); only the first is pinned'}),
('The Point at Lakeside','rentcafe_cards_clean','https://www.thepointatlakeside.com/floorplans',{}),
('Palma Downtown Doral','rentcafe_cards_clean','https://www.thepalmadoral.com/floorplans',{}),
('Sunset Gardens','rentcafe_cards_clean','https://www.livesunsetgardens.com/floorplans',{}),
('LaVida Apartments','rentcafe_cards_clean','https://www.rentlavida.com/floorplans',{}),
('Cherry Grove Village','entrata_fp_grid','https://cherrygrovevillage.prospectportal.com/miami/cherry-grove-village/conventional/',{}),
('Sanctuary Doral','sightmap','https://avantiresidential.com/property/sanctuary-doral/apartments/',{'api_url':'https://sightmap.com/app/api/v1/x1p8dnyovd6/sightmaps/94713'}),
('Gran Vista at Doral','rentcafe_startingat_clean','http://www.granvistadoral.com/floorplans',{'note':'Starting-at plan rents read from one clean browser load (2026-12-16); no plan images'}),
('Solena West Miami','sightmap_multi','https://www.solenawestmiami.com/floorplans',{'api_urls':['https://sightmap.com/app/api/v1/gow3oj2qw2m/sightmaps/109309','https://sightmap.com/app/api/v1/gow3oj2qw2m/sightmaps/109310'],'labels':['Phase I','Phase II'],'note':'two SightMaps (Phase I 109309, Phase II 109310)'}),
('Windsor Ludlam Trail Apartments','sightmap','https://www.windsorcommunities.com/properties/windsor-ludlam-trail/floorplans/',{'api_url':'https://sightmap.com/app/api/v1/jlw072j4v2y/sightmaps/80829'}),
# WIDE wave 2 (2026-12-16): live-tested with locked_scrape.scrape_property; PMI page title names the property; plans, no rent unless noted
('Fairway Apartments','resman_portal','https://pmiflorida.myresman.com/Portal/Applicants/Availability?a=1536&p=d184ef3f-7c86-41d0-987d-4fa25c8fd71c',{'no_page_images':True}),
('Saratoga Springs Apartments','resman_portal','https://pmiflorida.myresman.com/Portal/Applicants/Availability?a=1536&p=69892462-4ef3-483e-83a4-3e99b3c22491',{'no_page_images':True}),
('1700 Building','resman_portal','https://pmiflorida.myresman.com/Portal/Applicants/Availability?a=1536&p=65b5023e-cd84-41f2-87e8-d8a1d6a142ce',{'no_page_images':True}),
('Paradise Apartments','resman_portal','https://pmiflorida.myresman.com/Portal/Applicants/Availability?a=1536&p=0aa0ac50-288a-469f-8e43-83a469cb5f53',{'no_page_images':True}),
('Jade Gardens Apartments','resman_portal','https://pmiflorida.myresman.com/Portal/Applicants/Availability?a=1536&p=56d4e1d8-97c1-4d9a-9fa3-ab6bfa390d12',{'no_page_images':True}),
('Red Road Apartments','resman_portal','https://pmiflorida.myresman.com/Portal/Applicants/Availability?a=1536&p=49ece7de-efec-4135-82eb-b03d6d83486d',{'no_page_images':True}),
('MB Station','rentcafe_cards_auto','https://www.mbstationmiami.com/floorplans',{}),
('The Atlantic Doral','rentcafe_cards_auto','https://www.apartmentsindoralfl.com/floorplans',{}),
('Cascades at the Hammocks','rentcafe_cards_auto','https://www.cascadesatthehammocks.com/floorplans',{}),
('Platform 3750','rentcafe_cards_auto','https://www.platform3750.com/floorplans',{}),
('Westland 49 Apartments','entrata_fp_grid','https://westland49apartments.prospectportal.com/hialeah/westland-49-apartments/conventional/',{}),
('Gables 37 Grand','entrata_fp_grid','https://gables37grand.prospectportal.com/miami/gables-37-grand/conventional/',{}),
('Vista Lago at the Hammocks','rentcafe_startingat_clean','https://www.rentvistalago.com/floorplans',{'note':'Starting-at plan rents from one clean browser load (2026-12-16)'}),
('Green House at Dadeland Apartments','rentcafe_startingat_clean','http://www.greenhousedadeland.com/floorplans',{'note':'Starting-at plan rents from one clean browser load (2026-12-16)'}),
('Pura Vida Hialeah','rentcafe_startingat_clean','https://www.puravidahialeah.com/floorplans',{'note':'unit base rents from one clean browser load (2026-12-16)'}),
('The Point at Coral Gables','rentcafe_startingat_clean','https://www.thepointatcoralgables.com/floorplans',{'note':'unit Starting-at rents from one clean browser load (2026-12-16)'}),
('Legacy Lakeside','legacy_residential_plans','http://legacylakeside.com/floor-plans/',{'no_page_images':True}),
('Legacy Coral Palms','legacy_residential_plans','http://legacycoralpalms.com/floor-plans/',{'no_page_images':True}),
('Legacy Meadowgreen','legacy_residential_plans','http://legacymeadowgreen.com/floor-plans/',{'no_page_images':True}),
('Legacy Villa Vicenza','legacy_residential_plans','http://legacyvillavicenza.com/floor-plans/',{'no_page_images':True}),
('Legacy Las Palmas','legacy_residential_plans','https://www.legacyresidential.com/communities/legacylaspalmas/',{'no_page_images':True}),
('Pearl Dadeland','sightmap','https://www.pearldadeland.com/floorplans',{'api_url':'https://sightmap.com/app/api/v1/6m9pzy2vk12/sightmaps/50'}),
('Colony At Dadeland Apartments','text_rows','https://thecolony.prospectportal.com/floorplans',{'fetch':'clean','no_page_images':True,'note':'rent shown per plan on the Entrata page (Calculate lease terms); "max rent" cards are the highest of the plan',
  'patterns':[D(r'Phase 1 (?P<name>[A-Za-z]+) Beds / Baths: (?P<beds>\d) / (?P<baths>[\d.]+) Square footage: (?P<sqft>[\d,]+) (?:max )?rent: \$(?P<price>[\d,]+)/month',label='Phase 1 {name}')]}),
('Aciano Hialeah','text_rows','https://www.liveaciano.com/',{'fetch':'clean','no_page_images':True,'note':'starting base rent by bedroom type (home page FAQ); total monthly leasing price is higher by fees',
  'patterns':[D(r'Our (?P<name>studio|one bedroom|two bedroom|three bedroom) Starts at \$[\d,.]+ \| 12 Months Total Monthly Leasing Price \(Base Rent: \$(?P<price>[\d,]+)',price_basis='advertised_from')]}),
('701 Valencia Luxury Rental Apartments','text_rows','https://www.701valencia.com/residences',{'fetch':'clean','no_page_images':True,'note':'rent range for all residences',
  'patterns':[D(r'rental rates for these desirable floor plans range from \$(?P<price>[\d,]+) to \$(?P<price_hi>[\d,]+)',name='Residences (2-3 bedroom)',price_basis='advertised_range')]}),
('Palmera Apartments','text_rows','https://www.palmeradoral.com/apartments/fl/doral/floor-plans',{'fetch':'clean','no_page_images':True,'note':'plan cards: "From" figure used as rent, total with mandatory fees in the note',
  'patterns':[D(r'(?P<name>[A-Z]\d{0,2}) (?P<beds>\d|Studio) Bed (?P<baths>[\d.]+) Bath (?P<sqft>[\d,]+) Sq\.Ft Total Rent \+ Mandatory Fees \$(?P<total>[\d,]+) From \$(?P<price>[\d,]+)',price_basis='advertised_from')]}),
('Club Prado','text_rows','https://myclubprado2.prospectportal.com/floorplans/',{'fetch':'clean','no_page_images':True,'note':'Entrata plan cards (Greystar): base rent from the "+/month" figure; total monthly leasing price is higher by fees',
  'patterns':[D(r'(?P<name>[A-Z][a-z]+(?: I{1,3}| IV)?) Beds / Baths: (?P<beds>\d) / (?P<baths>[\d.]+) Square footage: (?P<sqft>[\d,]+) Total Monthly Leasing Price Starting from \$[\d,.]+ \S+: \$(?P<price>[\d,]+)\+/month',price_basis='advertised_from')]}),
('Regency Parc','text_rows','http://www.regencyparccoralgables.com/',{'fetch':'clean','no_page_images':True,'note':'Elite Sky Residences: "Rentals Starting From" figure on the building page',
  'patterns':[D(r'Rentals Starting From \$(?P<price>[\d,]+) Per Month',name='Sky Residences (2-4 bedroom)',price_basis='advertised_from')]}),
]
if __name__=='__main__':
    cfg=json.load(open(F+'listing_config.json')); by={p['property_name']:p for p in cfg['properties']}
    for n,b,u,pr in P:
        if n not in R: print('not in the roster now, skipped:',n); continue
        o=by.get(n,{}); b0=R[n]
        row={'objectID':slugify(n),'property_name':n,'address':b0['address'],'building_type':b0['building_type'],'backend':b,'url':u,'params':pr,
             'extractor_type':'browser' if b=='entrata_pp' else 'http','source_type':'first_party',
             'source_id':'src_'+hashlib.sha1(json.dumps([b,u,{k:v for k,v in pr.items() if k!='location_filter'}],sort_keys=True).encode()).hexdigest()[:8],
             'locked':True,'locked_from':'fiu_live_verified_2026-12-15'}
        if n in by: cfg['properties'][cfg['properties'].index(o)]=row
        else: cfg['properties'].append(row)
        by[n]=row
    # FIU condo communities (2026-12-16): one pin each on RealVista (Elijah's OK 2026-12-16; replaced florida_lux_rentals, which shows only the first
    # 24 listings of an area and bot-checks its property pages). Nothing for rent today = no rows (empty_ok).
    AD=json.load(open(F+'cache/condo_addresses.json')); import listing_adapters as _LA0; from listing_adapters_extra import addr_key; import re
    OWN={addr_key(a):k for k,v in AD.items() for a in v}
    for c in json.load(open(F+'added_buildings.json')):
        n=c['canonical_name']; full=sorted({a for x in c['county_addresses'] for a in AD.get(OWN.get(addr_key(x)),[x])}|{c['address'].split(',')[0]})
        pr={'addresses':full,'zips':re.findall(r'\b33\d{3}\b',c['address']),'community':n,'skip_file':'data/fiu/cache/realvista/sale_pages.json','history_file':'data/fiu/cache/platinum/area.json','empty_ok':True,'no_page_images':True,
            'note':'realvista.com public listing pages; personal use notice; relay with link approved 2026-12-16'}
        row={'objectID':slugify(n),'property_name':n,'address':c['address'],'building_type':'condo','backend':'realvista_rentals','url':'https://realvista.com/','params':pr,
             'extractor_type':'http','source_type':'locator',
             'source_id':'src_'+hashlib.sha1(json.dumps(['realvista_rentals',n],sort_keys=True).encode()).hexdigest()[:8],'locked':True,'locked_from':'fiu_condo_2026-12-16'}
        if n in by: cfg['properties'][cfg['properties'].index(by[n])]=row
        else: cfg['properties'].append(row)
        by[n]=row
    # auto pins checked live and by eye: add flags, lock
    FL={'Upland Park':{'drop_rows':r'^TEMP$'},'MiLine Miami':{'drop_images':['d8eecd46f8dfb11fcdfbe1005e085ba5.jpg']},'Green Briar West Apartments':{'drop_images':['596e7304a5055969']},
        'Coral Haven Apartments':{'drop_images':['*'],'no_page_images':True},'Valencia at Doral':{'image_base':'https://images.myrazz.com/uc-image/'},
        'Iberia Plaza Apartments':{'no_page_images':True}}
    for p in cfg['properties']:
        p['params'].update(FL.get(p['property_name'],{})); pr=p['params']
        import listing_adapters as _LA, http_extractors as _HX
        from pinned_sources import load_fml as _lf
        _be=_lf()[0]
        p['extractor_type']='http' if p['backend'] in _HX.EXTRACTORS else (_be.get(p['backend'],{}).get('type') or 'browser')   # browser-only backends (landmark, entrata_pp, rentcafe_ysi) fail as http
        p.setdefault('source_type','first_party')
        p['source_id']='src_'+hashlib.sha1(json.dumps([p['backend'],p['url'],{k:v for k,v in pr.items() if k!='location_filter'}],sort_keys=True).encode()).hexdigest()[:8]
        p['locked']=True; p['locked_from']=p.get('locked_from') if str(p.get('locked_from','')).startswith('fiu_condo') else 'fiu_live_verified_2026-12-15'
    json.dump(cfg,open(F+'listing_config.json','w'),indent=1,ensure_ascii=False); print(len(cfg['properties']))
