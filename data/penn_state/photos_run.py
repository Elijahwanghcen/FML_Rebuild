"""building_photos with per-host spacing: arpm.com 10 s and cached copies first, one request at a time per host. -> out/photos.json, then photo_fix.py"""
import sys,time,threading,io,json,collections,urllib.request,urllib.parse,os,hashlib
sys.path.insert(0,'../../aggregator'); import building_photos as BP, plan_images as PI
from polite import dest
SLOW={'arpm.com':10,'ethosapts.com':3,'toftreesapartments.com':3,'thecospace.com':3,'westcollegerealty.com':10,'pughcentre.com':10,'jeramarplaza.com':10,'noahsarkinvestments.com':3}
import re; AR={}
akey=lambda a:re.sub(r'-scaled(?=\.\w+$)','',re.sub(r'-\d{2,4}x\d{2,4}(?=\.\w+$)','',a))
for a in {x for f in('cache/arpm_images.json','cache/arpm_full.json') for v in json.load(open(f)).values() for x in v}:
    if dest(a).exists() and dest(a).stat().st_size: AR.setdefault(akey(a),[]).append(a)
locks=collections.defaultdict(threading.Lock); last={}; real=urllib.request.urlopen
class Resp(io.BytesIO):
    def __init__(s,d,u): super().__init__(d); s.u=u; s.headers={'Content-Type':'image/jpeg'}
    def geturl(s): return s.u
def get(req,timeout=25,**k):
    u=req.full_url; h=urllib.parse.urlparse(u).netloc.replace('www.','')
    for f in(dest(u),'scratch_img/p/'+hashlib.sha1(u.encode()).hexdigest()):
        if os.path.exists(f) and os.path.getsize(f): return Resp(open(f,'rb').read(),u)
    if h=='arpm.com':      # a cached copy of the same picture in another size
        k=akey(u)
        for a in sorted(AR.get(k,[]),key=lambda a:-os.path.getsize(dest(a))): return Resp(open(dest(a),'rb').read(),a)
    if h in('arpm.com','apartmentstore.com'): raise OSError('not cached, long crawl delay')
    if h=='noahsarkinvestments.com': req=urllib.request.Request(u.replace('https:','http:'),headers=dict(req.headers))
    with locks[h]:
        time.sleep(max(0,SLOW.get(h,0.3)-(time.time()-last.get(h,0))))
        try: r=real(req,timeout=timeout); d=r.read(40_000_000)
        finally: last[h]=time.time()
    os.makedirs('scratch_img/p',exist_ok=True); open('scratch_img/p/'+hashlib.sha1(u.encode()).hexdigest(),'wb').write(d); return Resp(d,r.geturl())
urllib.request.urlopen=get
# ARPM puts a flat brand bar on its photos, so the border test calls them plans. Names of real plans stay out; every photo is seen by eye later.
_gate=PI.image_gate; PLN={akey(x) for x in json.load(open('cache/q_arpm_plans.json'))} if os.path.exists('cache/q_arpm_plans.json') else set()
def gate(u,**k):
    g=_gate(u,**k)
    if 'arpm.com' in u and g.get('verdict')=='plan_like' and akey(u) not in PLN and not re.search(r'(?i)becfa|floor|plan|map|logo|-fp|_fp|EFF\.|BR(SM|LG|STND)',u.split('/')[-1]): g['verdict']='photo_like'
    return g
PI.image_gate=gate
if '--count' in sys.argv:
    c=collections.Counter(); t=collections.Counter()
    from pathlib import Path
    for b in json.load(open('out/buildings.json')):
        rd=Path('raw')/b['objectID']
        if not rd.is_dir(): continue
        m=json.loads((rd/'meta.json').read_text()) if (rd/'meta.json').exists() else {}
        for s,_,_ in BP.candidates(rd,m,b['website_url'])[:30]: h=urllib.parse.urlparse(s).netloc; c[h]+=1; t[h]+=not dest(s).exists()
    print([(h,n,t[h]) for h,n in c.most_common(45)]); sys.exit()
import subprocess; _run=subprocess.run
def run(a,**k):
    if a and a[0]=='curl' and any(x in a[-1] for x in('arpm.com','www.apartmentstore.com/','noahsark')) and 'i0.wp.com' not in a[-1]: raise OSError('skip')
    return _run(a,**k)
subprocess.run=run
sys.argv=['x','penn_state','--max','9']; BP.main()
