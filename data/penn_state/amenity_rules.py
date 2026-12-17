"""Phrase rules for amenities (copied from data/uiuc/amenities_manager.py): each hit keeps a verbatim quote. Used by amenities_manager.py."""
import re,sys
sys.path.insert(0,'../../aggregator')
import lxml.html
from enrich_amenities import TERMS,LAYER
CUT=r'Interested in|Request Details Close|Similar (?:Properties|Listings)|Other properties|Related Properties|View similar|Please Call our office'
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