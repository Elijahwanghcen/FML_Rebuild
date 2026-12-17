"""Image URLs on each cached ARPM building page (main property only): photos and floor plan images, largest size printed. -> cache/arpm_images.json"""
import json,re,sys
from polite import dest
P=json.load(open('listing_config.json'))['properties']; out={}
for p in P:
    t=json.dumps(p); U=list(dict.fromkeys(re.findall(r'https://www\.arpm\.com/property/[a-z0-9\-]+/',t)))
    for u in U:
        f=dest(u)
        if not f.exists(): print('not cached',p['objectID'],u); continue
        h=open(f,errors='replace').read()
        cut=re.search(r'(?i)similar[- ](?:listings|properties)|id="similar|property-similar',h); h=h[:cut.start()] if cut else h
        B={}
        for m in re.finditer(r'https://www\.arpm\.com/wp-content/uploads/(?:[^"\'\s<>),&]+?)\.(?:jpe?g|png|webp)',h):
            i=m.group(0); k=re.sub(r'-\d{2,4}x\d{2,4}(?=\.\w+$)|-scaled(?=[-.])','',i); w=re.search(r'-(\d{2,4})x\d{2,4}\.\w+$',i); w=int(w.group(1)) if w else 1800 if 'scaled' in i else 5000
            B.setdefault(k,[]).append((w,i))
        for k,v in B.items():
            good=[x for x in v if 900<=x[0]<=2100] or [max(v)]
            out.setdefault(p['objectID'],[]).append(min(good)[1])
import collections
n=collections.Counter(i for v in out.values() for i in set(v)); out={o:[i for i in dict.fromkeys(v) if n[i]<4 and 'becfa39e' not in i] for o,v in out.items()}
json.dump(out,open('cache/arpm_images.json','w'),indent=1)
plan=re.compile(r'(?i)floor[-_ ]?plan|layout|[-_]fp[-_.]|[-_]plan|\d ?(?:br|bed)|studio')
for o,v in out.items(): print(o,len(v),'PLAN',[i.split('/')[-1][:60] for i in v if plan.search(i.split('/')[-1])])
