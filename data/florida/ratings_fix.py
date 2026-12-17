"""Hand-read rating matches. Re-run after every places_enrich; anything not exact-name and not decided here is printed and must be read."""
import json,glob,re
REJECT={'tumblin-creek-condominiums':'different condo: Campus Point','campus-view-south-condominiums':'listing of Campus View, not of this part','campus-view-north-condominiums':'listing of Campus View, not of this part','the-crossing-at-santa-fe':'pin of the pool, not the complex','villas-of-mill-run':'nursing home nearby','old-row-on-12th':'neighbour: The Row on 3rd','old-row-at-latitude-29':'neighbour: Old Row at Ivy House',
 'bivens-cove':'different property: Tivoli, 2841 SW 13th St','old-row-at-freddie-s-garden':'neighbour: Old Row at Rosemary','old-row-at-carver-s-corner':'neighbour: Old Row at Eastwood',
 'mill-run-condominiums':'rental agency listing at 2233 SW 39th Way'}
KEEP={'lofts-oasis-condominiums':'same name and address, misspelled','upper-westside':'same building, same address','nine31-apartments':'same name, 931 W University','hub-university':'same building','hub-3rd-ave':'same building','university-terrace-condominiums':'condominium complex listing at the roster address 3921 SW 34th St',
 'rockwood-villas-condominiums':'condominium complex listing of that name; only listing of the complex','woodsedge-south-condominiums':'same complex, SW 35th Pl','creeks-edge-condominiums':'same address'}
if __name__=='__main__':
    f='private/places_enrich.json'; D=json.load(open(f)); bad=[]
    for s,why in REJECT.items():
        x=D.get(s)
        if not x: continue
        if x.get('google_name') and (not x.get('rejected_match') or x['google_name']==x['rejected_match']['google_name']):
            x['rejected_match']={k:x.get(k) for k in('google_name','google_rating','google_rating_count','place_id','rating_match')}|{'reason':why}
            x.update(google_name=None,google_rating=None,google_rating_count=None,place_id=None,rating_match='rejected')
        if x.get('rejected_match'): bad.append((s,x['rejected_match']['place_id']))
    json.dump(D,open(f,'w'),indent=1)
    p='private/place_ids.json'; I=json.load(open(p))
    for s,i in bad:
        if I.get(s)==i: del I[s]
    json.dump(I,open(p,'w'),indent=1)
    import ratings_list as L
    left=[c for c in L.chk if c[0] not in KEEP]
    v=[x for x in L.D.values() if isinstance(x,dict)]
    bad=[(s,i) for s,i in bad]
    print('rejected',len(bad),'of which had a rating',sum(D[s]['rejected_match']['google_rating'] is not None for s,_ in bad),'| rated now',sum(x.get('google_rating') is not None for x in v),'| listing without rating',sum(bool(x.get('google_name')) and x.get('google_rating') is None for x in v),'| no listing',sum(not x.get('google_name') for x in v)); print('UNREAD',left)
