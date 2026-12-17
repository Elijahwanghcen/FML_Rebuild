"""Adds photos judged by eye to cache/photo_drop.json. Argument: 'sheetIndex:n,n ...' against photo_check/index.json + the current out/photos.json."""
import json,os,sys
I=json.load(open('photo_check/index.json')); P=json.load(open('out/photos.json')); f='cache/photo_drop.json'; D=json.load(open(f)) if os.path.exists(f) else {}
for a in sys.argv[1:]:
    i,n=a.split(':'); k=I[i]; L=D.setdefault(k,[])
    for j in n.split(','):
        u=P[k]['gallery'][int(j)]['src']
        if u not in L: L.append(u)
json.dump(D,open(f,'w'),indent=1); print(sum(map(len,D.values())),'dropped in',len(D))
