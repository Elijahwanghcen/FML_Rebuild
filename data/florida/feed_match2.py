"""Match every unit of the managers' AppFolio feeds to ALL kept buildings: parcel prefixes (condo_ranges.json) or the exact roster address, then same street +-12 numbers as a LEAD only."""
import json,re,sys
sys.path.insert(0,'../../aggregator')
import throttled_lib, listing_adapters as LA, lxml.html
import unpriced as X
from common import haversine_m
AB={'PLACE':'PL','TERRACE':'TER','TERR':'TER','STREET':'ST','AVENUE':'AVE','DRIVE':'DR','ROAD':'RD','BOULEVARD':'BLVD','BLV':'BLVD','COURT':'CT','LANE':'LN','SOUTHWEST':'SW','NORTHWEST':'NW','SOUTHEAST':'SE','NORTHEAST':'NE','TENTH':'10TH','FIFTH':'5TH','TR':'TER','WEST':'W','EAST':'E','UNIVERISTY':'UNIVERSITY'}
def key(a):
    a=re.sub(r'\bS\.?W\.?\b','SW',a.upper()); a=a.replace('.',' '); m=re.match(r'\s*(\d+)(?:-\d+)?\s*[A-D]?\s+(.+)',a)
    if not m: return None
    w=[AB.get(x,x) for x in re.findall(r'[A-Z0-9]+',m.group(2).split(',')[0].split('#')[0])]; o=[]
    for x in w:
        o.append(re.sub(r'^(\d+)$',lambda q:q.group(1)+('TH' if q.group(1)[-1] not in '123' or q.group(1)[-2:] in('11','12','13') else {'1':'ST','2':'ND','3':'RD'}[q.group(1)[-1]]),x) if len(o) and o[0] in('SW','NW','SE','NE') and len(o)==1 else x)
        if x in('ST','AVE','PL','TER','DR','RD','BLVD','CT','LN','WAY','CIR'): break
    return int(m.group(1)),' '.join(o)
CR=json.load(open('condo_ranges.json')); own={}
for b in X.R:
    ks=[key(b['address'])]+[key(p) for p in (CR.get(b['canonical_name']) or {}).get('prefixes',{})]
    for k in ks:
        if k: own.setdefault(k,set()).add(b['canonical_name'])
def cards(s):
    h=LA.HX.fetch(f'https://{s}.appfolio.com/listings'); r=lxml.html.fromstring(h)
    for c in r.xpath("//div[contains(concat(' ',@class,' '),' listing-item ')]"):
        g=lambda cl:' '.join(' '.join(x.text_content() for x in c.xpath(f".//*[contains(concat(' ',@class,' '),' {cl} ')]")[:1]).split())
        yield g('js-listing-address'),g('js-listing-title'),(re.findall(r'\$[\d,]+',c.text_content()) or [''])[0],(re.findall(r'(?:\d+|Studio) ?(?:bd)? / [\d.]+ ba',c.text_content()) or [''])[0]
if __name__=='__main__':
    P={x['canonical_name'] for x in X.un} if isinstance(X.un,list) else set()
    for s in sys.argv[1:] or ['universityrealtyfl','exitrealty','ars','knrpropertymanagement','aligncommunities','alligator','union','watson','santafetrace']:
        try: C=list(cards(s))
        except Exception as e: print('##',s,str(e)[:60]); continue
        print('##',s,len(C))
        for a,t,p,bb in C:
            if not re.search(r'Gainesville|3260\d|3264\d|3265\d',a): continue
            k=key(a); m=own.get(k) or set()
            near=sorted({n for (num,st),ns in own.items() if k and st==k[1] and 0<abs(num-k[0])<=40 for n in ns}) if not m else []
            print(('HIT ' if m else 'near' if near else '-   '),a.replace(', Gainesville, FL','')[:44],'|',p,bb,'|',t[:48],'|',sorted(m) or near[:3],'*' if m&P else '')
