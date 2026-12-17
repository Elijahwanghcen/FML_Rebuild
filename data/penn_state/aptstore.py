"""The Apartment Store's State College list page carries its whole catalog as JSON ("postId", location, floorplans, leases): parse it -> cache/aptstore.json"""
import json,glob,re
from pathlib import Path
D=Path(__file__).resolve().parent
def parse(h):
    dec=json.JSONDecoder(); out={}
    for m in re.finditer(r'\{"postId":\d+,"post_title"',h):
        o,_=dec.raw_decode(h[m.start():]); out[o["postId"]]=o
    return list(out.values())
if __name__=='__main__':
    r=parse(open(glob.glob(str(D/'cache/pages/apartmentstore.com/locations_state-college*market*'))[0]).read())
    for o in r:
        if isinstance(o.get('location'),dict): o['location'].pop('place_id',None)
    json.dump(r,open(D/'cache/aptstore.json','w'),indent=1)
    for o in r:
        l=o['location'] or {}
        print(o['post_title'],'|',l.get('name'),l.get('city'),'|',o['affordable_housing'],'|',len(o['floorplans']),'plans|',[(f['title'][:22],f['min_price'],f['max_price'],all(x['fully_rented'] for x in f['leases'])) for f in o['floorplans'][:2]])
