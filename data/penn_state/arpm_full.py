"""Queue the original size of ARPM gallery photos (the page prints 150 px thumbnails). 4 interiors per building, one image per 10 s. -> cache/q_arpm_full.txt, cache/arpm_full.json"""
import json,re,collections
from polite import dest
BAD=re.compile(r'(?i)floor ?-?plan|layout|[-_]fp|becfa39e|map|logo|gym|fitness|study|laundry|parking|garage|lobby|\d ?-?br[-_. ].*type|lounge')
KIND=[('living',r'(?i)living|[-_]lr|lr[-_\d]|[-_]liv'),('kitchen',r'(?i)kit'),('bedroom',r'(?i)bed|[-_]br[-_\d.]|br[-_]?\d'),('bath',r'(?i)bath|[-_]ba[-_.]')]
key=lambda u:re.sub(r'-\d{2,4}x\d{2,4}(?=\.\w+$)','',u)
I=json.load(open('cache/arpm_images.json')); out={}
for o,L in I.items():
    T=[u for u in L if '-150x150.' in u and not BAD.search(u.split('/')[-1])]; pick=[]
    for k,rx in KIND:
        m=[u for u in T if re.search(rx,u.split('/')[-1]) and u not in pick]
        if m: pick.append(m[0])
    for u in T:
        if len(pick)>=4: break
        if u not in pick: pick.append(u)
    out[o]=[key(u) for u in pick[:4]]
json.dump(out,open('cache/arpm_full.json','w'),indent=1)
Q=[v[i] for i in range(4) for v in out.values() if len(v)>i]; open('cache/q_arpm_full.txt','w').write('\n'.join(dict.fromkeys(Q))+'\n'); print(len(out),len(set(Q)),collections.Counter(len(v) for v in out.values()))
