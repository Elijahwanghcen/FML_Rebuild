"""US Census geocoder pins for ADD rows that have an address but no pin. Cached in cache/geo_adds.json."""
import json,urllib.parse,urllib.request,pathlib
p=pathlib.Path('cache/geo_adds.json'); C=json.loads(p.read_text()) if p.exists() else {}
def pin(a):
    if a not in C:
        u='https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?'+urllib.parse.urlencode({'address':a,'benchmark':'Public_AR_Current','format':'json'})
        m=json.load(urllib.request.urlopen(u,timeout=40))['result']['addressMatches']
        C[a]=[m[0]['coordinates']['y'],m[0]['coordinates']['x'],m[0]['matchedAddress']] if m else None; p.write_text(json.dumps(C,indent=1))
    return C[a]
if __name__=='__main__':
    d=json.load(open('resolutions.json'))
    for r in d['resolutions']:
        if r['status']=='ADD' and not r.get('lat'):
            g=pin(r['property_address']); print(r['canonical_name'],g)
            if g: r['lat'],r['lng']=round(g[0],6),round(g[1],6)
    json.dump(d,open('resolutions.json','w'),indent=1,ensure_ascii=False)
