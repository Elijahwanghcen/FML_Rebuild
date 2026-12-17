"""photo_eye.py: photos rejected by eye on the contact sheets of 2026-12-16 (stock people, logos, skylines, landmarks, doubles, another building's photo)."""
import json,subprocess,sys
R="""the-markle-residence 3 4|20-fifth-avenue 0|96-fifth-avenue 0|145-east-16th-street 0|heritage-133-west-3rd 1|heritage-230-sullivan 1|heritage-81-sullivan 1|the-sierra-chelsea 0|101w15 2 3 4|780-greenwich 1 2 3 4|8-gramercy-park 2 3 4
eve-east-village 0|menno-house 0|the-westminster 3|21-chelsea 1 2 4|600-washington 4|avalon-bowery-place 1 2 3|88-leonard 0|the-artisan 1|ehs-new-yorker-residence 3 4|found-study-fidi 1|ehs-st-george-towers 3
international-house-nyc 0 1 2 3|the-vanguard-chelsea 4|arabella-101 1 2 4|beatrice 1|eos-nomad 3 4|one-sixty-madison 3|exhibit 1 3|plaza-east 3|40-gold 2 3 4|view-34 1 2|mabel 4|116-john 4|heritage-138-east-37th 4
90-west-street 3|70-pine 3|95-wall 2|10-hanover-square 0|riverwatch 0|34-berry 0|101-bedford 1|250n10 3|223-n-8th-street 4|180-montague 0|heritage-568-union 0 1|heritage-544-union 0 1|22-chapel 3
ava-fort-greene 1 2 3|ava-dobro 1 2 3|ava-high-line 1 2 3|hudson-house-west 2 4|hudson-house-east 2 4|radio-lofts 2 4|avalon-willoughby-square 1 2 3|avalon-west-chelsea 1 2 3|240-willoughby 1 2 3|hoyt-horn 0|the-brook 0|the-addison 2 4|33-bond-street 3
the-guild 0|the-journal 0 1|st-agnes-residence 0 1 2 3|windsor-court 2|125-court-street 4|cmpnd-15-central 1|house-55 3"""
P0=json.load(open('cache/photos_before_eye.json')); bad=json.load(open('photo_rejects.json')) if '--keep' in sys.argv else {}
if '--keep' not in sys.argv:
    for x in R.replace('\n','|').split('|'):
        o,*i=x.split(); bad[o]=[P0[o]['gallery'][int(k)]['src'] for k in i]
    json.dump(bad,open('photo_rejects.json','w'),indent=1)
def clean():
    P=json.load(open('out/photos.json'))
    for o,v in bad.items():
        g=[x for x in P[o]['gallery'] if x['src'] not in v][:5]; P[o]['gallery']=g
        if P[o]['cover'] in v or not g: P[o]['cover']=g[0]['src'] if g else None
    json.dump(P,open('out/photos.json','w'),indent=1); return P
P=clean()
if '--refill' in sys.argv:
    for o in bad:
        if len(P[o]['gallery'])<3:
            old=P[o]['gallery']; subprocess.run([sys.executable,'../../aggregator/building_photos.py','nyu','--only',o,'--max','14'],capture_output=True)
            Q=json.load(open('out/photos.json')); n=[x for x in Q[o]['gallery'] if x['src'] not in bad[o]]
            Q[o]['gallery']=old+[x for x in n if x['src'] not in {y['src'] for y in old}]; Q[o]['cover']=(P[o]['cover'] or (Q[o]['gallery'] or [{'src':None}])[0]['src']); json.dump(Q,open('out/photos.json','w'),indent=1); print(o,len(old),'->',len(Q[o]['gallery']),flush=True)
B={b['objectID'] for b in json.load(open('out/buildings.json')) if not b.get('publish_hold')}; P=json.load(open('out/photos.json'))
print('3+',sum(len(P[o]['gallery'])>=3 for o in B),'1-2',sum(0<len(P[o]['gallery'])<3 for o in B),'none',sum(not P[o]['gallery'] for o in B),'photos',sum(len(P[o]['gallery']) for o in B))
