"""171 condo/townhome communities of 40+ units within 5.2 km (cache/condos.json, county records) -> added_buildings.json, one row each, held.
Names come from the county's subdivision (plat) layer at the community's point (layer 28 NAME, cached in private/condo_subd_names.json) plus the main
building's street address, because one plat covers many communities; a plat name that is only a section code (544017) is left out and listed in
condo_unnamed.json. Not a Google source. Run before include_pinned (rebuild.sh does)."""
import json,re
H='/Users/elijahwangchen/FML_rebuild/data/fiu/'
C=[x for x in json.load(open(H+'cache/condos.json')) if x['units']>=40 and x['dist_m']<=5200]
S=json.load(open(H+'private/condo_subd_names.json'))
HOLD='condo community, no usable rent source yet'
ABBR=[(r'\bGDNS?\b','Gardens'),(r'\bESTS?\b','Estates'),(r'\bSUB\b','Subdivision'),(r'\bPK\b','Park'),(r'\bAPTS\b','Apartments'),(r'\bADDN\b','Addition'),(r'\bSEC\b','Section'),(r'\bPT\b','Part'),(r'\bAMEND\b','Amended'),(r'\bTR\b','Tract'),(r'\bREV\b','Revised'),(r'\bTERR?\b','Terrace')]
def plat(n):
    n=re.sub(r'\s+PB\s*[\d\-]+.*$','',n.strip(),flags=re.I)
    n=re.sub(r'\s+\d{1,5}\s+(?:NW|NE|SW|SE|W|E|N|S)\s+\d.*$','',n)           # a plat name that ends in an address
    n=re.sub(r'\s+DESC$','',n)
    for a,b in ABBR: n=re.sub(a,b,n,flags=re.I)
    return re.sub(r'\s+',' ',n).strip(' .')
def tc(s):
    s=s.title(); s=re.sub(r"'S\b","'s",s); s=re.sub(r'\b(Nw|Ne|Sw|Se)\b',lambda m:m.group(1).upper(),s); return re.sub(r'\bW\b(?= \w)','W',s)
def addr(a):
    a=re.sub(r'\s+',' ',a.strip()); m=re.match(r'^(\d+) (NW|NE|SW|SE|W|E|N|S) (\d+) (.*)$',a)
    if m:
        n=int(m.group(3)); suf='th' if 10<=n%100<=20 else {1:'st',2:'nd',3:'rd'}.get(n%10,'th'); a=f"{m.group(1)} {m.group(2)} {n}{suf} {m.group(4)}"
    return re.sub(r'(\d)(St|Nd|Rd|Th)\b',lambda m:m.group(1)+m.group(2).lower(),tc(a)).replace('Nw ','NW ').replace('Sw ','SW ').replace('Ne ','NE ').replace('Se ','SE ')
cen=json.load(open('/Users/elijahwangchen/FML_rebuild/campuses/fiu.json'))['neighborhoods']
import math
def area(la,ln):
    best=min(cen,key=lambda c:(c['center'][0]-la)**2+((c['center'][1]-ln)*0.9)**2); return best['name']
rows,left=[],[]
for x in C:
    p=plat(S[x['parent']][0]); a=x['addresses'][0]
    if len(re.findall(r'[A-Za-z]',p))<4: left.append({'address':a,'units':x['units'],'dist_m':x['dist_m'],'county_name':S[x['parent']][0],'why':'subdivision name is only a section code'}); continue
    rows.append({'canonical_name':f"{tc(p)} ({addr(a)})".replace('Subdivision Subdivision','Subdivision'),'aliases':[],'address':f"{addr(a)}, Miami, FL {x['zip']}",'building_type':'condo','entity_type':'condo_community',
        'source_families':['county'],'neighborhood':area(x['lat'],x['lng']),'pin_lat':x['lat'],'pin_lng':x['lng'],'lat':x['lat'],'lng':x['lng'],'coord_method':'county_condo_parcel','coord_review':False,
        'dist_campus_m':x['dist_m'],'units_est':x['units'],'year_built':x.get('year'),'rating_count':0,'needs_review':True,'resolution_status':'ADD','publish_hold':HOLD,
        'student_score':0,'tier':'C','reddit_threads':0,'website':None,'website_locked':False,'manager':None,
        'county_addresses':x['addresses'],'notes':'County records: %d units in %d+ buildings, built %s, ZIP %s. One row per community; name = county subdivision (plat) name + main building address.'%(x['units'],len(x['addresses']),x.get('year'),x['zip'])})
CN=json.load(open(H+'condo_names.json')); by={r['canonical_name']:r for r in rows}; drop=set()
for old,v in CN['renames'].items():
    r=by.get(old)
    if not r: continue
    r['aliases']=sorted(set(v['alias']+[old.rsplit(' (',1)[0]]))
    for m in v.get('merge',[]):
        o=by.get(m)
        if o: r['units_est']+=o['units_est']; r['county_addresses']=r['county_addresses']+o['county_addresses']; r['notes']+=' Merged with the county row at '+o['address'].split(',')[0]+' ('+str(o['units_est'])+' units).'; drop.add(m)
    r['notes']+=' Everyday name from two independent results: '+'; '.join(v['sources'])+'.'; r['canonical_name']=v['name']
for old,al in CN['aliases_only'].items():
    if old in by: by[old]['aliases']=sorted(set(by[old]['aliases']+al))
rows=[r for r in rows if r['canonical_name'] not in drop]
# RELEASE: a community with a checked current rent in the latest units file (brokerage list adapter, source_type locator) is no longer held
import glob,sys
sys.path.insert(0,'/Users/elijahwangchen/FML_rebuild/aggregator')
from enrich_site import slugify as _sl
_uf=sorted(glob.glob(H+'out/units_20*.json'))
if _uf:
    _u=json.load(open(_uf[-1])); _u=_u if isinstance(_u,list) else _u['units']
    _priced={r['property_objectID'] for r in _u if r.get('price_min') and r.get('source_type')=='locator'}
    for r in rows:
        if _sl(r['canonical_name']) in _priced: r['publish_hold']=None; r['notes']+=' Rent from a public brokerage list (locator), see its unit rows.'
# an alias shared by two places belongs to neither (rule, 2026-12-16): drop any alias that appears on 2+ rows or equals another row's plat/everyday name
import collections as _c
_cnt=_c.Counter(a.lower() for r in rows for a in set(r.get('aliases') or []))
for r in rows: r['aliases']=[a for a in (r.get('aliases') or []) if _cnt[a.lower()]==1]
# a renamed row whose plat name is shared keeps it in its unique form, plat name + main address, so nothing becomes unfindable
_old_full={v['name']:(old,old.rsplit(' (',1)[0].lower()) for old,v in CN['renames'].items()}
for r in rows:
    o=_old_full.get(r['canonical_name'])
    if o and _cnt[o[1]]>1 and o[0]!=r['canonical_name']: r['aliases']=sorted(r['aliases']+[o[0]])
# an alias that is another row's own name goes; no alias twice on a row
_nm=_c.Counter(r['canonical_name'].lower() for r in rows)
for r in rows: r['aliases']=sorted({a for a in r['aliases'] if not _nm[a.lower()]})
print('shared aliases removed:',sorted(a for a,n in _cnt.items() if n>1))
# PAGE TO POINT TO: no condo community has a site of its own, so its page at a local brokerage is the link (Elijah, 2026-12-16)
import os
_pg=json.load(open(H+'condo_pages.json')) if os.path.exists(H+'condo_pages.json') else {}
for r in rows:
    if r['canonical_name'] in _pg: r['website']=_pg[r['canonical_name']]; r['source_type']='locator'
# no such page: the public page of the unit rented last (photo, rent, date), see past_links.py
_pl=json.load(open(H+'past_links.json')) if os.path.exists(H+'past_links.json') else {}
for r in rows:
    if r['canonical_name'] not in _pg and r['canonical_name'] in _pl: r['website']=_pl[r['canonical_name']]; r['source_type']='locator'
json.dump(rows,open(H+'added_buildings.json','w'),indent=1); json.dump(left,open(H+'condo_unnamed.json','w'),indent=1)
print(len(rows),'rows,',len(left),'left out')
