"""Green Street albums without captions: which image is a plan drawing? plan_images.image_gate (flat border) -> candidates, then eye check on the sheet."""
import json,re,sys,io,os,urllib.request
sys.path.insert(0,'../../aggregator')
from webtext import fetch_html
from plan_images import image_gate
from concurrent.futures import ThreadPoolExecutor
h=fetch_html('https://greenstrealty.com/properties/search/student','cache/peek',render='never')
P=[json.loads(x) for x in re.findall(r'class="property-info-json">(.*?)</script>',h,re.S)]
R={b['website'].rstrip('/').rsplit('/',1)[1] for b in json.load(open('roster_final.json')) if 'greenstrealty.com' in (b.get('website') or '')}
jobs=[]
for p in P:
    if p['slug'] not in R: continue
    for f in p['fplans']:
        if re.search('roommate match',f['title'] or '',re.I): continue
        al=f['album'] or []
        if any(re.search(r'\bplan\b|layout',str(a.get('caption') or ''),re.I) for a in al): continue
        for a in al[:3]+al[-2:]: jobs.append((p['slug'],(f['title'] or '').strip(),a['img']))
jobs=list(dict.fromkeys(jobs)); print(len(jobs),'images to check')
def go(j):
    g=image_gate(f'https://www.greenstrealty.com/image/{j[2]}/600'); return j,g.get('verdict')
out={}
with ThreadPoolExecutor(4) as ex:
    for (s,t,i),v in ex.map(go,jobs):
        if v=='plan_like': out.setdefault(s,{}).setdefault(t,i)
json.dump(out,open('cache/greenst_plan_images_cand.json','w'),indent=1); print(sum(len(v) for v in out.values()),'plan-like')
