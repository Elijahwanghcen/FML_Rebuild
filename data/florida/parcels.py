"""Parcel facts per roster row from the public Florida statewide cadastral layer (plain HTTP, read only).
Address-number query first, then a point query. Owner kept only when it is a company, never a person."""
import json,re,sys,urllib.parse,urllib.request,hashlib,pathlib,time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
B='https://services9.arcgis.com/Gh9awoU677aKree0/arcgis/rest/services/Florida_Statewide_Cadastral/FeatureServer/0/query'
C=pathlib.Path('cache/parcels'); C.mkdir(parents=True,exist_ok=True)
ENT=re.compile(r'\b(LLC|L L C|INC|LP|LTD|LLP|CORP|CO|TRUST CO|ASSOC|ASSN|ASSOCIATION|COMPANY|PARTNERS\w*|HOUSING|AUTHORITY|UNIVERSITY|CITY|COUNTY|STATE|FUND|REIT|PROPERTIES|APARTMENTS|HOLDINGS|VENTURE|CHURCH|FOUNDATION)\b')
def q(p):
    p=dict({'f':'json','returnGeometry':'false','outFields':'PARCEL_ID,DOR_UC,PHY_ADDR1,NO_RES_UNT,NO_BULDNG,ACT_YR_BLT,OWN_NAME','resultRecordCount':'2000'},**p)
    k=C/(hashlib.sha1(json.dumps(p,sort_keys=True).encode()).hexdigest()[:16]+'.json')
    if k.exists(): return json.loads(k.read_text())
    for i in range(4):
        try:
            d=json.load(urllib.request.urlopen(B+'?'+urllib.parse.urlencode(p),timeout=60))
            if 'features' in d:
                r=[f['attributes'] for f in d['features']]
                for x in r:
                    if not ENT.search(x.get('OWN_NAME') or ''): x['OWN_NAME']='individual owner'
                k.write_text(json.dumps(r)); return r
        except Exception as e: pass
        time.sleep(2+3*i)
    return None
def key(a):
    m=re.match(r'\s*(\d+)\w?\s*(?:-\s*\d+)?\s+(N|S|E|W|NW|NE|SW|SE|Northwest|Northeast|Southwest|Southeast|West|East|North|South)\.?\s+(\d+)?',(a or '').replace('.',''),re.I)
    if not m: return None
    d={'northwest':'NW','northeast':'NE','southwest':'SW','southeast':'SE','west':'W','east':'E','north':'N','south':'S'}.get(m[2].lower(),m[2].upper())
    rest=a[m.end(2):].strip(' .').split()[0].upper() if not m[3] else m[3]
    return m[1],d,rest
def summ(r):
    if not r: return {}
    uc=Counter(x['DOR_UC'] for x in r); condo=[x for x in r if x['DOR_UC'] in('004','04')]
    o=Counter(x['OWN_NAME'] for x in r).most_common(3)
    return {'parcels':len(r),'use':dict(uc),'condo_units':len(condo),'res_units':int(sum(x['NO_RES_UNT'] or 0 for x in r)),'buildings':int(sum(x['NO_BULDNG'] or 0 for x in r)),'year':Counter(int(x['ACT_YR_BLT'] or 0) for x in r).most_common(1)[0][0],'owners':o,'addr':r[0]['PHY_ADDR1']}
def one(b):
    out={'name':b['canonical_name'],'address':b.get('address')}
    if b.get('lat'):
        d=0.0009 if b.get('building_type')=='condo' else 0.00035
        r=q({'where':'1=1','geometry':f"{b['lng']-d:.6f},{b['lat']-d*.87:.6f},{b['lng']+d:.6f},{b['lat']+d*.87:.6f}",'geometryType':'esriGeometryEnvelope','inSR':'4326','spatialRel':'esriSpatialRelIntersects'})
        k=key(b.get('address') or '')
        if r is None: out['error']=1; return out
        g={}
        for x in r: g.setdefault((x['PARCEL_ID'] or '')[:5],[]).append(x)
        out['match']=summ([x for x in r if k and (x['PHY_ADDR1'] or '').startswith(f"{k[0]} {k[1]} {k[2]}")])
        out['groups']=sorted(({'pid':p,**summ(v)} for p,v in g.items()),key=lambda z:-(z['res_units'] or z['parcels']))[:4]
    return out
if __name__=='__main__':
    R=json.load(open(sys.argv[1]))
    with ThreadPoolExecutor(4) as ex: O=list(ex.map(one,R))
    json.dump(O,open('parcel_facts.json','w'),indent=1)
    print(len(O),sum(1 for o in O if o.get('match')),sum(1 for o in O if o.get('error')))
