"""More candidates for buildings with <3 kept photos: deeper into their own saved + live pages, minus what the eye check removed."""
import sys,json,re; sys.path.insert(0,'../../aggregator')
import building_photos as BP, lxml.html
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
P=json.load(open('out/photos.json')); RM=json.load(open('photos_removed.json')); B={b['objectID']:b for b in json.load(open('out/buildings.json'))}
bad={u for v in RM.values() for u in v}; LOC=re.compile('gatorrentals|swamprentals')
f0=BP.candidates
def cands(rd,meta,w,pages=None):
    c=f0(rd,meta,w,pages) if pages else f0(rd,meta,w)
    return [x for x in c if x[0] not in bad and not LOC.search((x[2] or '')+x[0])]
BP.candidates=cands
def one(s):
    b=B.get(s); rd=Path('raw')/s
    if not b or not rd.is_dir(): return s,[]
    have=[x['src'] for x in (P.get(s) or {}).get('gallery') or []]
    try: _,r=BP.pick(s,b,rd.resolve(),12)
    except Exception as e: return s,[]
    return s,[g for g in r['gallery'] if g['src'] not in have and g['src'] not in bad][:8]
S=open('short_ids.txt').read().split()
with ThreadPoolExecutor(6) as ex: R=dict(ex.map(one,S))
R={s:v for s,v in R.items() if v}; json.dump(R,open('photos_round2.json','w'),indent=1); print(len(S),'short;',len(R),'with new candidates',sum(map(len,R.values())))
