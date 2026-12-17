"""Phrase reader for buildings still under 5 amenity terms: hand-vetted phrases looked up in short segments of the building's OWN pages
(saved, else fetched live). No LLM. Evidence = the segment. Locator pages are never read (they print their whole search-filter list)."""
import sys,json,re,glob,os; sys.path.insert(0,'../../aggregator')
import throttled_lib, listing_adapters as LA, enrich_amenities as E, unpriced as X
from webtext import to_text
from common import is_ils
from urllib.parse import urljoin
M=[('Fitness Center',r'fitness (center|room|facility|studio)|\bgym\b|workout (room|facility)|cardio'),('Swimming Pool',r'swimming pool|resort[- ]style pool|sparkling pool|\bpools?\b(?! table)'),('Hot Tub',r'hot tub|jacuzzi|whirlpool|\bspa\b(?! ?tub)'),
('Basketball Court',r'basketball'),('Volleyball Court',r'volleyball'),('Pickleball/Tennis Court',r'tennis|pickleball'),('Business Center',r'business center|computer (lab|center)'),('Study Lounge (Open)',r'study (lounge|area|space)'),('Study Rooms (Private)',r'study rooms?|private study'),
('On-Site Parking',r'(on[- ]?site|free|ample|off[- ]street|resident|assigned|reserved|covered|complimentary) parking|parking (available|included)'),('Parking Garage',r'parking garage|garage parking'),('Bicycle Parking/Storage',r'bike (rack|storage|parking)|bicycle (storage|parking|rack)'),('EV Charging',r'(ev|electric (car|vehicle)) charg'),
('Pets Allowed',r'pet[- ]friendly|pets? (are )?(allowed|welcome)|(dog|cat)[- ]friendly|(cats|dogs) (allowed|welcome)'),('Pet Park/Dog Run',r'(dog|pet|bark) (park|run|area)'),('Outdoor Lounge/Courtyard',r'courtyard|outdoor (lounge|living|seating)|fire ?pit'),('Coffee Bar',r'coffee (bar|station|lounge)'),('Game Room',r'game ?room|billiard|pool table'),
('BBQ/Grill Stations',r'\bgrill(s|ing)?\b|bbq|barbecue'),('Movie/Screening Room',r'(movie|media|screening) (room|theater)'),('Resident Lounge/Clubhouse',r'club ?house|club ?room|resident lounge'),('24/7 Maintenance',r'24[- /]?(hour|hr|7) (emergency )?maintenance|emergency maintenance'),('On-Site Management',r'on[- ]?site (management|manager|staff|leasing|office)|professional (on[- ]?site )?management'),
('Package Service/Lockers',r'package (locker|service|receiving|room|accept)'),('Recycling',r'recycling'),('Valet Trash',r'valet (trash|waste)|(trash|waste) valet'),('Controlled Access/Gated',r'gated|controlled[- ]access|key ?fob'),('Elevators',r'\belevators?\b'),('On-Site Laundry',r'(on[- ]?site|community) laundry|laundry (facilit|room|center|care)'),
('Storage Units',r'(extra|additional|outside|exterior|private) storage|storage (unit|closet|room)'),('Smoke-Free Community',r'(smoke|smoking)[- ]free|non[- ]smoking'),('Individual Liability Leases',r'individual (lease|liabilit)|by[- ]the[- ]bed leas'),('Roommate Matching Offered',r'roommate match'),
('Furnished Units',r'(?<!un)furnished|furniture (package|included)'),('Utilities Included',r'utilities (are )?included|all[- ]inclusive'),('Internet/Cable Included',r'(internet|wi-?fi|cable)[\w ,&/+-]{0,30}included|(free|complimentary|high[- ]speed) (high[- ]speed )?(internet|wi-?fi|cable)'),
('In-Unit Washer/Dryer',r'(in[- ](unit|home|apartment|residence)|full[- ]size[d]?|in every)[\w ,&/-]{0,24}(washer|laundry)|washers?( and| &|/| ?\+)? ?/?dryers?(?! (connection|hook))'),('Dishwasher',r'dishwasher'),('Microwave',r'microwave'),('Refrigerator',r'refrigerator|\bfridge'),('Garbage Disposal',r'(garbage|food|waste)? ?disposal\b'),
('Stainless-Steel Appliances',r'stainless[- ]steel'),('Stone/Granite Countertops',r'(granite|quartz|stone|marble)[\w -]{0,18}counter|counter ?tops? (in|of) (granite|quartz)'),('Hardwood/Laminate Floors',r'hardwood|laminate floor|vinyl plank|wood[- ](style|look|inspired|plank) (vinyl |plank )?floor|luxury vinyl|plank flooring|wood floor'),('Ceiling Fans',r'ceiling fans?'),
('Balconies',r'balcon(y|ies)|private patio|patio(s)? (or|and|&) '),('Walk-In Closets',r'walk[- ]in closet'),('Private/En-Suite Bathroom',r'private bath|en[- ]?suite|attached bath|own (private )?bath'),('Smart TV Included',r'smart tv|(50|55|60|65)["-]? ?(inch|in)? ?tv'),('Air Conditioning',r'air[- ]condition|central (heat|air|a/?c)')]
M=[(t,re.compile(p,re.I)) for t,p in M if t in E.TERMS or print('not a term',t)]
NO=re.compile(r"nearby|near by|minutes? (from|to|away)|walk to|close to|across from|\bno\b|\bnot\b|without|can't|restaurant|\bmall\b|\bpark is\b|state park|connections?|hook-?ups?|deposit|per month|pest|fee\b|contact us|cookie",re.I)
def texts(s,b):
    m=json.load(open(f'raw/{s}/meta.json')).get('pages',{}) if os.path.exists(f'raw/{s}/meta.json') else {}; out=[]
    for k,u in m.items():
        p=f'raw/{s}/{k}.html'
        if os.path.exists(p) and u and not re.search('swamprent|gatorrent|condosingaines|savvygaines|dawnrealty|bexrealty',u) and not is_ils(u): out.append((u,open(p,errors='replace').read()))
    if not out:
        for u in dict.fromkeys([(X.C.get(s) or {}).get('url'),b.get('website')]):
            if not u or is_ils(u) or re.search(r'swamprent|gatorrent|appfolio|buildium|condosingaines|localhomesearch',u) or s=='parkside-apartments': continue
            root=u if re.search('bantaproperties|desimone|pinewoodprop|circaprop|morgan-prop',u) else re.match(r'https?://[^/]+/?',u).group(0)
            for v in dict.fromkeys([root,u]):
                try: h=LA._rendered(v)
                except Exception: continue
                out.append((v,h))
                for l in [urljoin(v,x) for x in re.findall(r'href=["\']([^"\'#]+)',h) if re.search('amenit|feature',x,re.I)][:2]:
                    try: out.append((l,LA._rendered(l)))
                    except Exception: pass
    return out
if __name__=='__main__':
    H=set(json.load(open('held.json'))); res=[]
    for b in X.R:
        s=X.slugify(b['canonical_name']); f=f'raw/{s}/amenities.json'; a=json.load(open(f)) if os.path.exists(f) else {'slug':s,'amenities':{},'n':0,'pages_read':[]}
        if a.get('n',0)>=5 or b['canonical_name'] in H: continue
        T=texts(s,b); n0=a.get('n',0); am=a['amenities']
        for u,h in T:
            for seg in re.split(r'[,;•|\n]|\.\s| - | – ',to_text(h,keep_links=False)):
                seg=re.sub(r'\s+',' ',seg).strip()
                if not 3<=len(seg)<=160 or NO.search(seg): continue
                for t,p in M:
                    if t not in am and p.search(seg): am[t]={'status':E.qualifier(seg),'evidence':seg[:160],'evidence_type':'stated','source_url':u,'method':'phrase_map'}
        a['n']=len(am); a['features']={L:sorted(t for t in am if E.LAYER.get(t)==L) for L in('apartment','community','premium')}; a['llm_skipped']=True
        if T: os.makedirs(f'raw/{s}',exist_ok=True); json.dump(a,open(f,'w'),indent=1)
        res.append((s,n0,a['n'],len(T)))
    print(len(res),'read; now >=5:',sum(r[2]>=5 for r in res)); print('still under 5:',[(r[0],r[2],r[3]) for r in res if r[2]<5])
