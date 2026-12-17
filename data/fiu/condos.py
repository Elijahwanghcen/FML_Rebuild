"""Condo complexes within 5.2 km from the county layer, with the largest company owner's unit count (bulk owner = a real rental source).
Individual owners are never stored."""
import json,re
import parcels as p
from collections import defaultdict,Counter
rows=p.pull("CONDO_FLAG = 'Y' AND DOR_CODE_CUR LIKE '04%'",5200)
g=defaultdict(list)
for r in rows: g[r['attributes']['PARENT_FOLIO'] or r['attributes']['FOLIO'][:9]].append((r['attributes'],r['geometry']))
out=[]
ENT=re.compile(r'LLC|INC|CORP|LTD| LP| L P|TRUST\b',re.I)
for k,v in g.items():
    y=sum(x[1]['y'] for x in v)/len(v); x_=sum(x[1]['x'] for x in v)/len(v)
    ow=Counter((x[0]['TRUE_OWNER1'] or '').strip() for x in v if ENT.search(x[0]['TRUE_OWNER1'] or ''))
    top=ow.most_common(1)[0] if ow else ('',0)
    st=Counter(re.sub(r'\s+\S*\d\S*$','',(x[0]['TRUE_SITE_ADDR'] or '')) for x in v)
    out.append({'parent':k,'units':len(v),'addresses':[a for a,_ in st.most_common(4)],'zip':(v[0][0]['TRUE_SITE_ZIP_CODE'] or '')[:5],'year':Counter(x[0]['YEAR_BUILT'] for x in v).most_common(1)[0][0],'lat':y,'lng':x_,'dist_m':round(p.haversine_m(*p.C,y,x_)),'top_entity':top[0] if top[1]>=8 else '', 'top_n':top[1]})
out.sort(key=lambda o:o['dist_m']); json.dump(out,open('cache/condos.json','w'),indent=1)
print(len(rows),len(out),sum(o['units']>=40 for o in out))
print('BULK')
for o in out:
    if o['top_n']>=10: print(o['dist_m'],o['units'],o['year'],o['addresses'][:2],o['top_entity'],o['top_n'])
print('>=100 units')
for o in out:
    if o['units']>=100: print(o['dist_m'],o['units'],o['year'],o['addresses'][:2],o['zip'])
