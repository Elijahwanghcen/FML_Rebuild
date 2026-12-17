import json
from collections import defaultdict
from build_master import key
I=defaultdict(list)
for f in json.load(open('cache/champaign_addr.json')):
    p=f['properties']
    if f['geometry'] and p['AddNum'] and p['StreetName']:
        k=key(' '.join(str(x) for x in (p['AddNum'],p['StreetPreDir'],p['StreetName'],p['StreetPostType']) if x)); c=f['geometry']['coordinates']
        if k: I[(k,'Savoy' if p['City']=='Savoy' else 'Champaign')].append((c[1],c[0]))
for e in json.load(open('cache/osm_addr_urbana.json')):
    t=e['tags']; k=key(t['addr:housenumber'].split(';')[0]+' '+t['addr:street'])
    if k: I[(k,t.get('addr:city','Urbana'))].append((e.get('lat') or e['center']['lat'],e.get('lon') or e['center']['lon']))
for r in json.load(open('cache/urbana_rental.json')):
    k=key(r.get('property_address') or ''); g=(r.get('georeference') or {}).get('coordinates')
    if k and g and (k,'Urbana') not in I: I[(k,'Urbana')].append((g[0],g[1]))
def find(a,c):
    v=I.get((key(a),c)); return dict(lat=v[0][0],lng=v[0][1]) if v else None
