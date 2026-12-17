"""Amenities for buildings on manager-portfolio pages, no LLM: phrase rules on the page's main text (nav/footer/forms cut), each with a verbatim quote,
plus University Group's feature list (ids decoded from the pop-up its pages show: cache/ug_features_seen.jsonl) and Green Street's property JSON.
Same output shape as enrich_amenities.extract -> raw/<slug>/amenities.json. Own-site buildings keep the LLM pass."""
import json,re,sys,os,html
sys.path.insert(0,'../../aggregator')
import lxml.html
from enrich_amenities import TERMS,LAYER
from enrich_site import slugify
from build_master import key
V=[('Fitness Center',r'fitness (?:center|room|facility)|\bgym\b(?! nearby)|workout room|exercise room'),('Swimming Pool',r'(?<!car)(?<!whirl)\bswimming pool|\boutdoor pool|\bpool with\b'),('Hot Tub',r'hot tub'),('Sauna/Steam Room',r'\bsauna\b|steam room'),
('Pickleball/Tennis Court',r'tennis court|pickleball'),('Basketball Court',r'basketball (?:court|area)'),('Study Rooms (Private)',r'(?:private )?study rooms?'),('Study Lounge (Open)',r'study (?:lounge|area|space)s?'),('Conference Rooms',r'conference rooms?'),
('On-Site Parking',r'(?:off[- ]street|on[- ]?site|covered|uncovered|lot|reserved|assigned|garage|free|underground)[ \w/]{0,14}parking|parking (?:is )?(?:available|space|spot|lot|permit)s?|parking options'),('Parking Garage',r'parking garage|garage parking|underground parking|attached garage'),('Bicycle Parking/Storage',r'bi(?:ke|cycle) (?:parking|storage|racks?|room)|bike racks'),('EV Charging',r'\bev charg|electric vehicle charg'),
('Pets Allowed',r'pets? (?:are )?(?:welcome|allowed|friendly|considered|ok\b|accepted)|pet[- ]friendly|cats? (?:are )?(?:welcome|allowed|ok)|up to \d (?:cats|pets)'),('Pet Park/Dog Run',r'dog (?:park|run)|pet park'),
('Outdoor Lounge/Courtyard',r'courtyard|outdoor (?:patio|lounge|seating|courtyard)[ \w]*'),('Rooftop Sun Deck',r'roof ?top (?:deck|terrace|patio|lounge)|sun ?deck'),('Game Room',r'game room|recreation room'),('BBQ/Grill Stations',r'\bbbq\b|grill(?:ing)? (?:area|station)s?|\bgrills\b'),('Resident Lounge/Clubhouse',r'club ?house|resident(?:s)? lounge|community lounge|amenity center with a lounge'),
('24/7 Maintenance',r'24[- /]?(?:hour|hr|7)[- ](?:emergency )?(?:maintenance|service)'),('On-Site Management',r'on[- ]?site (?:management|manager)'),('Package Service/Lockers',r'package (?:room|lockers?|service|delivery)|parcel lockers?'),('Recycling',r'\brecycling\b'),
('Controlled Access/Gated',r'(?:secured?|controlled|limited|keyed|key ?fob|key ?card|intercom)[- ]?(?:building |entry |front )?(?:access|entry|entrance|entrances|building|door|doors)|secure entry with intercom|security entrance|locked entr\w+'),('Elevators',r'\belevators?\b'),
('On-Site Laundry',r'(?:on[- ]?site|onsite|shared|common|coin[- ]?op\w*)[ -]laundry|laundry (?:facilities |room )?(?:is )?(?:on[- ]?site|in (?:the )?building|facility|facilities|room)|laundry on site'),('Storage Units',r'(?:additional|basement|attached|extra) storage|storage (?:units?|lockers?|area)'),('Smoke-Free Community',r'smoke[- ]free|no smoking|non[- ]smoking'),
('Individual Liability Leases',r'individual(?:ized)? leas(?:es? available|ing)|prices displayed are for individual leases|by[- ]the[- ]bed leas\w+|leased? by the bed'),('Roommate Matching Offered',r'room ?mate match\w*'),('Guarantor Program',r'no co-?signer needed'),('Furnished Units',r'(?<!un)(?<!un-)\b(?:fully |completely )?furnished\b(?! or unfurnished)|furniture package'),
('Utilities Included',r'(?:heat|water|sewer|garbage|trash|all utilities)[\w ,/&]{0,60}(?:is|are)? ?included(?! in the util)|utilities included|rent includes [\w ,/&]*(?:water|heat|trash)|pays (?:for )?(?:water|heat|sewer|garbage)[\w ,]*'),
('Internet/Cable Included',r'(?:internet|wi-?fi|fiber)[\w ,/&\-]{0,60}(?:is |are )?(?:also )?(?:included|free)|(?:rent|fee) (?:includes|covers)[\w ,/&\-]{0,60}internet|free (?:high[- ]speed |fiber )?(?:internet|wi-?fi)|rent includes[\w ,&]*internet'),
('In-Unit Washer/Dryer',r'(?:in[- ]?(?:unit|apartment|suite)|in each (?:unit|apartment))[ ,\w&/-]{0,20}(?:washers?|laundry|w/d)|(?:washers?(?: ?/ ?| and | & )dryers?|laundry|washer & dryer)[ \w]{0,12} ?in[ -]?(?:each |every |your |the |all )?(?:units?|apartments?|suite)|(?:full size )?(?:stackable )?washers?(?: ?/ ?| and | & )dryers? (?:included|provided)'),
('Dishwasher',r'\bdish ?washers?\b'),('Microwave',r'\bmicrowaves?\b'),('Refrigerator',r'\brefrigerators?\b|\bfridge\b'),('Garbage Disposal',r'garbage disposals?|\bdisposal\b'),('Stainless-Steel Appliances',r'stainless[- ]steel'),('Stone/Granite Countertops',r'(?:granite|quartz|marble|solid[- ]surface)[ \w]{0,12}(?:counter ?-?tops?|counters|kitchen)?'),
('Hardwood/Laminate Floors',r'(?:hard ?wood|laminate|vinyl plank|plank|wood)[\w -]{0,12}floor\w*|luxury vinyl[\w ]*|(?:lvp|lvt)\b'),('Ceiling Fans',r'ceiling fans?'),('Balconies',r'\bbalcon(?:y|ies)\b|private (?:enclosed |fenced[- ]in )?(?:back )?(?:patio|deck|porch)(?:es|s)?'),('Walk-In Closets',r'walk[- ]?in closets?'),('Private/En-Suite Bathroom',r'(?:private|en[- ]?suite|own|attached) bath(?:room)?s?|one private bathroom per bedroom'),
('Smart TV Included',r'(?:smart|flat[- ]?screen|\d\d["”]?(?: inch)?) ?(?:tvs?|televisions?)\b[\w ]*'),('Air Conditioning',r'(?:central|window|wall)[ /-]?(?:heat(?:ing)?[ /&]*(?:and )?)?(?:a/?c\b|air\b)[\w ]*|air[- ]condition\w*|heat(?:ing)? (?:and|&|/) a/?c|heating and air|central a/c')]
RX=[(t,re.compile(r,re.I)) for t,r in V]; assert all(t in TERMS for t,_ in RX),[t for t,_ in RX if t not in TERMS]
NEG=re.compile(r"\b(?:no|not|without|don.t|none|un)\s*(?:\w+\s){0,2}$|tenant (?:is )?(?:pays|responsible)[^.|]*$|utilities tenant responsibility[^|]*$",re.I)
UGF={1:('On-Site Laundry','Onsite Laundry'),2:('On-Site Parking','Off Street Parking Available'),3:('Balconies','Private Balconies'),4:('Balconies','Private Patios'),5:('Controlled Access/Gated','Secure Building'),7:('Dishwasher','Dishwasher'),9:('Hardwood/Laminate Floors','Hardwood Floors'),10:('In-Unit Washer/Dryer','In-unit Laundry'),15:('24/7 Maintenance','24-Hour Maintenance'),19:('Furnished Units','Furnished'),23:('Fitness Center','Fitness Center'),27:('Roommate Matching Offered','Roommate Matching'),28:('Smart TV Included','Smart TV'),29:('Elevators','Elevator')}
GSA={'Dishwasher':'Dishwasher','Washer/dryer in unit':'In-Unit Washer/Dryer','Balcony':'Balconies','Covered Parking':'On-Site Parking','Laundry in building':'On-Site Laundry','Elevator':'Elevators','Parking Garage':'Parking Garage','Gym & Fitness Center':'Fitness Center'}
U={p['seo_url']:p for p in json.load(open('cache/mgr/ug_getallproperties.json'))['properties']}
CUT=r'Interested in multiple listings|Reserve Your Showing|Full Furnished \||SCHEDULE A SHOWING \| Complete|Similar (?:Properties|Listings)|Other properties|View similar|Contact Us - Home Page'
def main_text(h):
    d=lxml.html.fromstring(h.encode(),parser=lxml.html.HTMLParser(encoding='utf-8'))
    for b in d.xpath('//script|//style|//nav|//footer|//header|//form|//select|//noscript|//*[@role="navigation"]'):
        if b.getparent() is not None: b.drop_tree()
    for b in d.xpath('//li|//p|//div|//br|//h1|//h2|//h3|//h4|//td|//span'): b.tail=(b.tail or '')+(' \n ' if b.tag!='span' else ' ')
    t=re.sub(r'(\s*\n\s*)+',' | ',d.text_content()); t=re.sub(r'[ \t\xa0]+',' ',t); m=re.search(CUT,t)
    return t[:m.start()] if m else t
def scan(t,url,found):
    for term,rx in RX:
        if term in found: continue
        for m in rx.finditer(t):
            if NEG.search(t[max(0,m.start()-90):m.start()]) : continue
            a=max(t.rfind(c,0,m.start()) for c in '|.!;')+1; ends=[i for i in (t.find(c,m.end()) for c in '|.!;') if i>0]; b=min(ends) if ends else len(t)
            q=t[a:b].strip()
            if re.search(r'^no\b|^pets allowed no|not included|no pets|not allowed|parking -? ?no\b|no balcon',q,re.I) and term in('Pets Allowed','On-Site Parking','Balconies','Utilities Included','Internet/Cable Included'): continue
            if term in('Utilities Included','Internet/Cable Included') and re.search(r'utility fee|fee of \$',q,re.I): continue   # a paid monthly utility fee is not "included"
            if len(q)>140: s=max(0,m.start()-a-40); q=t[a:b][s:s+140].strip()
            st='select' if re.search(r'select (?:units|apartments)|some (?:units|apartments)|most units|\d (?:bed|bedroom) units? have',q,re.I) else 'optional' if re.search(r'available (?:for|at)|optional|additional (?:fee|cost)|for a fee|\$\d+ ?/|\$\d+ (?:per|a) month',q,re.I) else 'present'
            found[term]={'status':st,'evidence':q,'evidence_type':'stated','source_url':url,'method':'phrase_rule'}; break
if __name__=='__main__':
    M={x['name']:x for x in json.load(open('cache/manual_full.json'))}; own={b['canonical_name'] for b in json.load(open('cache/roster_own.json'))}; ns=[]; zero=[]
    E={}
    for r in json.load(open('cache/mgr_rows.json')): E.setdefault((r['city'] or 'Champaign',key(r['address'].split(',')[0])),[]).append(r)
    from webtext import fetch_html
    import listing_adapters, listing_adapters_extra as LX, glob
    CARDS=[]
    for f in ('fairlawn','jsjproperty','roysebrinkmeyer','campuspm','weinercompanies'):
        for c in lxml.html.parse(f'cache/mgr/{f}.html').getroot().xpath('//div[contains(concat(" ",@class," ")," listing-item ")]'):
            g=lambda k:' '.join(c.xpath(f'(.//*[contains(@class,"{k}")])[1]')[0].text_content().split()) if c.xpath(f'.//*[contains(@class,"{k}")]') else ''
            CARDS.append((g('js-listing-address'),f'https://{f}.appfolio.com/listings',g('js-listing-title')+' | '+g('js-listing-description')))
    GS={}
    for x in re.findall(r'class="property-info-json">(.*?)</script>',fetch_html('https://greenstrealty.com/properties/search/student','cache/peek',render='never'),re.S): p=json.loads(x); GS[p['slug']]=p
    for b in json.load(open('roster_final.json')):
        n=b['canonical_name']
        if n in own or n not in M: continue
        s=slugify(n); found={}; pages=[]
        if not os.path.isdir('raw/'+s): continue
        u=b['website'] or ''; x=M[n]; rs=[r for k in x['members'] for r in E.get((x['city'],k),[])]
        for r in rs:
            sl=r['url'].rstrip('/').rsplit('/',1)[1]
            if r['manager']=='Green Street Realty' and sl in GS:
                for a in (GS[sl]['amenities'] or '').split(','):
                    if a.strip() in GSA: found.setdefault(GSA[a.strip()],{'status':'present','evidence':a.strip(),'evidence_type':'stated','source_url':r['url'],'method':'property_json'})
            if r['manager']=='University Group' and sl in U:
                for i in (U[sl]['feature'] or '').split(','):
                    if i.isdigit() and int(i) in UGF: t,e=UGF[int(i)]; found.setdefault(t,{'status':'present','evidence':e,'evidence_type':'stated','source_url':r['url'],'method':'property_json'})
                scan(re.sub(r'\s+',' ',html.unescape(re.sub(r'<(?:/p|br|/li)[^>]*>',' | ',U[sl]['full_description'] or ''))).replace('\xa0',' ') and re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',re.sub(r'<(?:/p|br|/li)[^>]*>',' | ',U[sl]['full_description'] or '')))),r['url'],found); pages.append('property_json')
        p=f'raw/{s}/home.html'
        if os.path.exists(p) and 'ugroupcu' not in u: scan(main_text(open(p,errors='replace').read()),u,found); pages.append('home')
        for a,u2,d in CARDS:
            if x['city'] in a and LX._addr_matches(a,[x['address'].split(',')[0]]+[z for z in x['aliases'] if re.match(r'\d',z)]): scan(d,u2,found); pages.append('appfolio_card')
        json.dump({'slug':s,'amenities':found,'features':{L:sorted(t for t in found if LAYER.get(t)==L) for L in('apartment','community','premium')},'n':len(found),'pages_read':pages,'method':'deterministic (amenities_manager.py)'},open(f'raw/{s}/amenities.json','w'),indent=1)
        ns.append(len(found)); 
        if not found: zero.append(n)
    ns.sort(); print(len(ns),'median',ns[len(ns)//2],'zero',len(zero),zero[:60])
