"""ARPM buildings: exterior first, then the originals of the gallery thumbnails. -> raw/<slug>/gallery0.html (read before the other galleries)"""
import json,re,os
from polite import dest
I=json.load(open('cache/arpm_images.json')); F=json.load(open('cache/arpm_full.json')); n=0
for o in I:
    if not os.path.exists(f'raw/{o}/meta.json'): continue
    ext=[u for u in I[o] if re.search(r'(?i)ext|front|building|aerial|entry',u.split('/')[-1]) and '-150x150.' not in u and dest(u).exists() and dest(u).stat().st_size]
    PL=set(json.load(open('cache/q_arpm_plans.json'))) if os.path.exists('cache/q_arpm_plans.json') else set()
    mid=[u for u in I[o] if u not in ext and '-150x150.' not in u and u not in PL and dest(u).exists() and dest(u).stat().st_size and not re.search(r'(?i)becfa|floor|plan|map|-fp|_fp|BR\d*(-\d+x\d+)?\.(jpg|png)$',u.split('/')[-1])]
    L=ext[:2]+mid[:8]+[u for u in F.get(o,[]) if dest(u).exists() and dest(u).stat().st_size]
    if not L: continue
    open(f'raw/{o}/gallery0.html','w').write('<html><body>'+''.join(f'<img src="{u}" alt="">' for u in L)+'</body></html>')
    M=json.load(open(f'raw/{o}/meta.json')); M['pages']['gallery0']=next((u for u in M['pages'].values() if 'arpm.com/property' in u),None) or 'https://www.arpm.com/'; json.dump(M,open(f'raw/{o}/meta.json','w'),indent=1); n+=1
print(n)
