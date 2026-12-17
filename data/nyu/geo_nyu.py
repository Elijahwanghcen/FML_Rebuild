"""geo_nyu.py: seed2.tsv -> cache/geo.json. NYC rows: city GeoSearch (address -> BBL), then PLUTO by BBL (homes, year, class, owner). NJ rows: US Census geocoder."""
import sys,json,re,time,urllib.parse as U,concurrent.futures as cf
sys.path.insert(0,'../../aggregator')
from common import http_get,norm_addr,haversine_m
def get(u): return json.loads(http_get(u,'cache/geo') or '{}')
BK={'Downtown Brooklyn','Williamsburg','Brooklyn Heights','DUMBO','Fort Greene','Greenpoint','Prospect Heights','Boerum Hill'}
def rows():
    for l in open('seed2.tsv'):
        p=(l.rstrip('\n').split('|')+['']*7)[:7]
        if p[0]: yield p
def one(p):
    a=p[1]; r={}
    if '?' in a: return p,r
    if 'Jersey City' in a or 'Hoboken' in a:
        j=get('https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?benchmark=Public_AR_Current&format=json&address='+U.quote(a+', NJ'))
        m=(j.get('result') or {}).get('addressMatches') or []
        if m: r=dict(lat=m[0]['coordinates']['y'],lng=m[0]['coordinates']['x'],match=m[0]['matchedAddress'])
        return p,r
    boro='Brooklyn' if p[2] in BK or 'Brooklyn' in a else 'Manhattan'
    q=a.replace(', Brooklyn','')
    j=get('https://geosearch.planninglabs.nyc/v2/search?size=5&text='+U.quote(q+', '+boro+', NY'))
    for f in j.get('features',[]):
        pr=f['properties']
        if pr.get('borough')!=boro or pr.get('housenumber','').split('-')[0]!=re.match(r'\d+',q)[0]: continue
        bbl=((pr.get('addendum') or {}).get('pad') or {}).get('bbl')
        r=dict(lat=f['geometry']['coordinates'][1],lng=f['geometry']['coordinates'][0],match=pr['label'],bbl=bbl,hood=pr.get('neighbourhood')); break
    if r.get('bbl'):
        k=get("https://data.cityofnewyork.us/resource/64uk-42ks.json?$select=bbl,address,zipcode,bldgclass,unitsres,yearbuilt,ownername,numfloors,condono&bbl="+r['bbl'])
        if k: r['pluto']=k[0]
    return p,r
if __name__=='__main__':
    out={}
    with cf.ThreadPoolExecutor(4) as ex:
        for p,r in ex.map(one,list(rows())): out[p[0]]=dict(row=p,**r)
    st=[(float(s['gtfs_latitude']),float(s['gtfs_longitude']),s['stop_name'],s['daytime_routes']) for s in json.load(open('cache/subway.json'))]
    st+=[(40.7166,-74.0329,'Exchange Place','PATH'),(40.7196,-74.0431,'Grove St','PATH'),(40.7267,-74.0338,'Newport','PATH'),(40.7329,-74.0629,'Journal Square','PATH'),(40.7361,-74.0291,'Hoboken','PATH')]
    C=(40.7295,-73.9965)
    for n,d in out.items():
        if d.get('lat'):
            d['m']=round(haversine_m(*C,d['lat'],d['lng'])); s=min(st,key=lambda s:haversine_m(s[0],s[1],d['lat'],d['lng'])); d['stn']=[round(haversine_m(s[0],s[1],d['lat'],d['lng'])),s[2],s[3]]
    json.dump(out,open('cache/geo.json','w'),indent=1)
    print(len(out),'no coords:',[ (n,d['row'][1]) for n,d in out.items() if not d.get('lat')])
