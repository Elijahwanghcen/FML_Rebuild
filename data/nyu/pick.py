"""pick.py: geo.json + scope rule -> final.json (kept rows) and cut.tsv (why not)"""
import json,re
g=json.load(open('cache/geo.json'))
KEEP={'Kips Bay Court':'next to NYU Langone','View 34':'next to NYU Langone','Plaza East':'next to NYU Langone','530 Second Avenue':'next to NYU Langone','Hudson House East':'in NYU directory','Hudson House West':'in NYU directory','Radio Lofts':'in NYU directory','CMPND 15 Central':'in NYU directory','Gateway Battery Park City':'','City Tower':'geocode wrong, next to DeKalb Av','Aquablu at Newport':'geocode wrong','Bisby at Newport':'geocode wrong','The Pier':'','70 Columbus':'','90 Columbus':'','Hudson Square North':'','Hudson Square South':'','485 Marin':'','One Grove':'','The Journal':'','The Agnes':'','Aria 7 Platt':''}
GONE={'The Villager':'city record: 1 home','The Caldwell':'no address, bot check','Dalabar':'5 homes','26 Jane Street':'one building with 24 Jane Street','Union Square Apartments':'city record: hotel','Independence Plaza':None}
NORTH={'41 Park','20 Park','The Dian','165 East 35th Street','The Nash','House 39','300 East 39th','Murray Hill Tower'}
keep=[];cut=[]
for n,d in g.items():
    p=d['row']; pl=d.get('pluto') or {}; stu=p[3]=='student_housing'; nj='Jersey City' in p[1] or 'Hoboken' in p[1]; m=d.get('m'); s=(d.get('stn') or [None])[0]
    bk='Brooklyn' in (d.get('match') or ''); why=GONE.get(n)
    if not why and n not in KEEP and not stu:
        if m is None: why='no coordinates'
        elif nj and s>350: why='%d m from PATH'%s
        elif bk and s>500: why='%d m from the subway'%s
        elif not nj and not bk and m>1830 and s>510: why='%d m from the subway'%s
        elif n in NORTH: why='north of 34th Street'
        elif not nj and m>1600 and int(float(pl.get('unitsres') or 0)) in range(1,20): why='%s homes outside the Village'%pl['unitsres']
    (cut.append((n,p[1],why)) if why else keep.append(n))
json.dump({n:g[n] for n in keep},open('cache/final.json','w'),indent=1); open('cut.tsv','w').write('\n'.join('|'.join(c) for c in cut)+'\n')
print(len(keep),len(cut)); print('\n'.join(' | '.join(c) for c in cut))
import collections; print(collections.Counter(('student' if g[n]['row'][3]=='student_housing' else 'NJ' if re.search('Jersey|Hoboken',g[n]['row'][1]) else 'BK' if 'Brooklyn' in (g[n].get('match') or '') else 'MN') for n in keep))
