"""holds.py: publish_hold in resolutions.json for every building with no rent and no current layout in the latest refresh"""
import json,glob,sys; from collections import Counter; from urllib.parse import urlparse
sys.path.insert(0,'../../aggregator'); from enrich_site import slugify
U=json.load(open(sorted(glob.glob('out/units_20*.json'))[-1])); B=json.load(open('blocked_hosts.json')); by={}
for r in U: by.setdefault(r['property_objectID'],[]).append(r)
LIST={'298 Mulberry','Pearl House','19 St. Marks','Eleventh and Third','Untitled on Avenue A','The Knox','205 North 9th'}
WHY={'Eleventh and Third':'its rents are on its on-site.com portal, whose terms forbid automatic reading and copying','19 St. Marks':'its rents are on its on-site.com portal, whose terms forbid automatic reading and copying','Untitled on Avenue A':'its rents are on a rentcafe.com portal that refused us',
 '70 Charlton':'no site of its own found: 70-charlton.com is a brokerage page (Highline Residential) with condo sale and rental listings; the units are condos rented by their owners','The Grayson':'no site of its own found: thegraysonnyc.com calls itself an informational website that publishes no leasing terms (not the leasing office); its leasing broker corcoran.com refused us (403)','EHS 301 First':'its page sells summer terms only (May 30 - Aug 7, 2027)','EHS East Village Residence':'its page shows no rates','Broad Exchange Building':'its own page lists apartments for sale, not for rent',
 'The Ashland':'its site shows no rents or layouts; its on-site.com portal forbids automatic reading and copying','THE FLAG New York':'its site shows no rates','Aqua House':'availability is on a securecafe.com portal that shows a bot check','Independence Plaza':'its page loaded: 0 apartments available today',
 "St. Mary's Residence":'its site shows no rates','Webster Apartments':'site refused us (403) during the crawl','The Caroline':'its address leads to panamequities.com, which refused us (403)'}
def why(n,h):
    if n in WHY: return WHY[n]
    if n in LIST: return 'availability only on StreetEasy, a listing site we never use'
    if h in B: return f'{h} refused us or showed a bot check; not asked again'
    if 'manhattanskyline' in h: return 'manhattanskyline.com stopped answering on 2026-12-15; read it at the second refresh'
    if 'bettina' in h: return "manager's page shows no available apartment of this building"
    return None
R=json.load(open('roster_enrich.json')); res=json.load(open('resolutions.json')); C=Counter(); out=[]
L=res if isinstance(res,list) else res.get('resolutions',res)
idx={(r.get('name') or r.get('canonical_name')):r for r in L}
for b in R:
    n=b['canonical_name']; rows=by.get(slugify(n),[]); h=urlparse(b.get('website') or '').netloc.lower()
    pr=[r for r in rows if r.get('base_rent')]; lay=[r for r in rows if not str(r['name']).startswith('(')]
    k='priced' if pr else 'layouts only' if lay else 'held'; C[k]+=1; w=None
    if k=='held':
        w=why(n,h) or ('own page loaded: no apartment available today, no layouts shown' if rows else 'own site shows no rents and no layouts')
        out.append((n,w))
    r=idx[n]; 
    if w: r['publish_hold']=w
    else: r.pop('publish_hold',None)
json.dump(res,open('resolutions.json','w'),indent=1,ensure_ascii=False); print(C)
for x in sorted(out,key=lambda x:x[1]): print(' |'.join(x))
