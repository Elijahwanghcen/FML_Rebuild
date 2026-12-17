"""Hand-reviewed identity for every ranked row: rows on the curated manager list (cache/manual_full.json) are KEEP with name, site and manager
locked; every other row is dropped with a reason. Run by run_roster.sh."""
import json,re,sys,math
from build_master import key
M=json.load(open('cache/manual_full.json')); R=json.load(open('roster_ranked.json'))
def cty(a): return 'Urbana' if 'Urbana' in (a or '') else 'Savoy' if 'Savoy' in (a or '') else 'Champaign'
def nk(a): return key((a or '').split(',')[0])
A={}; N={}
for x in M:
    for k in x['members']+[nk(x['address'])]: A.setdefault((x['city'],k),x)
    N[x['name']]=x
WHY=[(r'housing\.illinois\.edu|Residence Hall|University Housing|University of Illinois|\(PAR\)|\(FAR\)|\(ISR\)|\(LAR\)|Ikenberry|Wassaja|Nugent|Orchard Downs|Ashton Woods|Goodwin','university housing (assigned by the university, not rented off campus)'),
(r'Fratern|Soror|Delta Zeta|SigLig|Bop House','Greek house or chapter'),(r'Evans Scholar','scholarship house'),
(r'Nabor House|Stratford House|Chabad|Koinonia|Brown House|Sutton|Union Pillars','member, religious or cooperative house: rooms by membership, not leased like an apartment'),
(r'Co-?op|COUCH','member-run co-op house'),
(r'Senior|Round Barn|Steer Place|Windsor of Savoy|Brookdale|Prairie Winds|Sunnycrest|Florida House|Town Center|Eden Supportive|Washington Square|Homestead|Parkview','senior, supportive or age-restricted housing'),
(r'Parker Glen|Crystal View|Prairie Green|Winfield Village|Providence|Bristol Place|Douglass Square|Housing Authority','income-restricted housing'),
(r'Condomin|Fields East|Whiteline','condominium association: units sold and let one by one'),
(r'Landing at Legends|Fields South|Villas at Ashland|Courtyards At Prairie','more than 6.5 km out or single-family/condo stock, no or one sign of student demand'),
(r'Ameren|Food Stor|Off-Campus Commu|Devonshire|Housing Information|Hotel|Suites by|Realty|Management|JSM Apartments|LINC Apartments|R Rentals','office, store, bus stop or other place that is not a building for rent')]
out=[]; used=set(); left=[]
R2=sorted(R,key=lambda b:'manual' not in b['source_families'])
for b in R2:
    n=b['canonical_name']; a=b.get('address'); c=cty(a)
    x=A.get((c,nk(a))) if a and nk(a) else None
    if not x: x=N.get(n)
    if x and x['name'] in used:
        out.append(dict(original_name=n,status='ALIAS_TO' if n!=x['name'] else 'REJECT_PROPERTY_ROW',alias_to=x['name'],address=a,reason='second record of the same building')); continue
    if x:
        used.add(x['name']); keepal={x['name'],*x['aliases']}
        bad=[q for q in [n]+b['aliases'] if q not in keepal and (re.search(r'[^\x00-\x7f]',q) or re.search(r"Apt\b|Unit|'s |Bed|Spacious|Boxes|Adda|UIUC Home|Yinan|Yuang|Brennan|Robert|Realty|Management|Student Living$|^JSM Living$|^Bankier Apartments$|^Bailey Apartments$|^Mc Kinley In|^Ch$|^Building|^Apartment|\bLtd\b|Properties$|University Group",q))]
        e=dict(original_name=n,status='KEEP',canonical_name=x['name'],property_address=x['address'],manager=x['manager'],aliases_add=x['aliases'],aliases_remove=bad,reason='on a local manager list / own site; '+(f"{x['units']} units, {x['units_src']}" if x['units'] else x['units_src'] or 'named community'))
        if x['url']: e['website_url']=x['url']
        if x['hold']: e['publish_hold']=x['hold']; e['website_url']=None
        if x['name']=='309 Green': bad.append('Lofts54')   # it is 54 E Chalmers: lofts54.com opens Green Street Realty, and Reddit lists it beside 309 Green
        bad+=[q for q in b['aliases'] if q in N and q!=x['name'] or q.startswith('Royse + ') or 'Building' in q]
        if n!=x['name']: b['aliases']=list(dict.fromkeys([n]+b['aliases'])); b['canonical_name']=x['name']; e['original_name']=x['name']; e['aliases_remove']=bad
        out.append(e); continue
    blob=n+' '+(b.get('website') or '')+' '+' '.join(b['aliases'])
    why=next((w for rx,w in WHY if re.search(rx,blob,re.I)),None)
    if not why: why='no own site or manager page found; map or directory pin only'; left.append((n,a,b['dist_campus_m'],b.get('website')))
    out.append(dict(original_name=n,status='REJECT_PROPERTY_ROW',address=a,reason=why))
for x in M:
    if x['name'] in used: continue
    if not x['lat']: left.append(('NO POSITION',x['name'])); continue
    out.append(dict(original_name=x['name'],status='ADD',canonical_name=x['name'],property_address=x['address'],website_url=x['url'],manager=x['manager'],aliases_add=x['aliases'],lat=x['lat'],lng=x['lng'],building_type='apartment',miss_cause='merged_into_neighbour_by_discovery',publish_hold=x['hold'],reason='on a local manager list; fell out or was folded into a neighbour in the merge'))
json.dump(R,open('roster_ranked.json','w'),indent=1)
json.dump({'_comment':'UIUC hand review of every ranked row, 2026-12-15 (gen_resolutions.py).','resolutions':out},open('resolutions.json','w'),indent=1)
from collections import Counter
print(Counter(r['status'] for r in out)); print('ADD:',[r['original_name'] for r in out if r['status']=='ADD']); print('LEFT:',left)
