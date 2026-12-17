"""County address points (one per unit) + parcels -> cache/gis_parcels.json: per parcel: addresses, units, landmark names, owner (organisations only), type, centre, distance."""
import json,re,math,collections as c
def g(n):
    F=json.load(open(f'cache/gis/{n}.json'))
    if n=='addr':
        for f in F:
            if f.get('geometry'): f['attributes']['Lat'],f['attributes']['Long']=f['geometry']['y'],f['geometry']['x']
        F=[f for f in F if f['attributes']['Lat'] and f['attributes']['St_Name']]
    return F
C=(40.7965,-77.8628)
def dist(a,b): return math.hypot((a[0]-b[0])*110574,(a[1]-b[1])*111320*math.cos(math.radians(40.8)))
ORG=re.compile(r'\b(LLC|L L C|LP|L P|LLP|INC|LTD|CO|CORP|COMPANY|ASSOC\w*|PARTNER\w*|PROPERT\w*|REALTY|RENTALS?|INVEST\w*|APART\w*|APTS?|TRUST|UNIVERSITY|CONDO\w*|HOLDINGS?|GROUP|ENTERPRISES?|AUTHORITY|HOUSING|MANAGEMENT|CHURCH|BOROUGH|TOWNSHIP|COUNTY|FRATERNITY|SORORITY|CLUB|FOUNDATION|ALUMNI|HOUSE|CENTER|VENTURE|DEVELOP\w*|REAL ESTATE|BANK|CAPITAL|L P A)\b')
own={x['attributes']['TAXIDNUM']:x['attributes'] for x in g('boro_parcels')}
par={x['attributes']['TAXIDNUM']:x['attributes'] for x in g('parcels')}
pts=c.defaultdict(list)
for f in g('addr'):
    a=f['attributes']
    if a['TaxID'] and a['FCODE'] in (1900,1905,1902,1903,1960,1961,1962,1963,1964): pts[a['TaxID']].append(a)
    elif a['TaxID']: pts[a['TaxID']].append(a)
lu=c.Counter()
out=[]
for t,A in pts.items():
    base=c.defaultdict(set)
    for a in A: base[f"{a['Add_Number']}{(' '+a['AddNum_Suf']) if a['AddNum_Suf'] else ''} {a['STNAME']}"].add((a['Building'] or '',a['Floor'] or '',a['Unit'] or a['ADDRESSLABEL']) if a['Unit'] else None)
    units=sum(max(1,len(s-{None})) for s in base.values())
    lat=sum(a['Lat'] for a in A)/len(A); lng=sum(a['Long'] for a in A)/len(A)
    p=par.get(t,{}); o=own.get(t,{})
    nm=(o.get('Name') or '').strip()
    out.append(dict(tax=t,type=p.get('Type_') or o.get('Type_'),twp=p.get('Township') or A[0]['Inc_Muni'],units=units,addr={k:len(s-{None}) or 1 for k,s in base.items()},landmarks=sorted({a['LandmkName'] for a in A if a['LandmkName']}),owner=(nm if ORG.search(nm.upper()) else ('individual owner' if nm else None)),mail=(' '.join(filter(None,[o.get('Mail1'),o.get('Mail2'),o.get('PostOffice')])) if ORG.search(nm.upper()) else None),lat=round(lat,6),lng=round(lng,6),dist=round(dist(C,(lat,lng))),living=p.get('LivingArea'),sale=p.get('DateSale'),fcode=dict(c.Counter(a['FCODE'] for a in A))))
out.sort(key=lambda r:r['dist']); json.dump(out,open('cache/gis_parcels.json','w'),indent=0)
if __name__=='__main__':
    m=[r for r in out if r['units']>=5 and r['type'] not in('CO','CS','CX')]
    print(len(out),len(m),sum(r['dist']<2500 for r in m),c.Counter(r['type'] for r in m),c.Counter(r['twp'] for r in m))
    L=c.defaultdict(lambda:[0,0,0,set()])
    for f in g('addr'):
        a=f['attributes']
        if a['LandmkName']: x=L[a['LandmkName']]; x[0]+=1; x[1]+=a['Lat']; x[2]+=a['Long']; x[3].add(a['ADDRESS'].split(' ')[0]+' '+a['STNAME'])
    print(len(L)); print('\n'.join(f"{k}|{v[0]}|{round(dist(C,(v[1]/v[0],v[2]/v[0])))}|{sorted(v[3])[:2]}" for k,v in sorted(L.items(),key=lambda z:-z[1][0]) if v[0]>=5))
