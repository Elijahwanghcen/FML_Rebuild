"""photo_fix.py: buildings with a rent or layouts but under 3 photos: render their own page (and its gallery page) and run building_photos again."""
import json,re,subprocess,sys
from pathlib import Path
from urllib.parse import urljoin,urlparse
sys.path.insert(0,'../../aggregator'); import listing_adapters as LA
B=json.load(open('out/buildings.json')); P=json.load(open('out/photos.json')); X=json.load(open('blocked_hosts.json')); C={p['objectID']:p for p in json.load(open('listing_config.json'))['properties']}
for b in B:
    o=b['objectID']
    if b.get('publish_hold') or len(P[o]['gallery'])>=3: continue
    u=b['website_url'] or ''; c=C.get(o,{})
    if c.get('backend')=='greystar_page' or urlparse(u).netloc in X: u=c['url']
    if not u or urlparse(u).netloc in X: print(o,'no page we may read'); continue
    rd=Path('raw')/o; rd.mkdir(exist_ok=True); m=json.loads((rd/'meta.json').read_text()) if (rd/'meta.json').exists() else {}
    try:
        h=LA._rendered(u); 
        if 'greystar.com' in u: h=h.split('Recommended')[0]
        (rd/'gallery_r.html').write_text(h); m.setdefault('pages',{})['gallery_r']=u; g=[urljoin(u,x) for x in re.findall(r'href="([^"#]*(?:gallery|photos)[^"#]*)"',h) if not re.search(r'\.(css|js|jpe?g|png)',x)]
        g=[x for x in g if urlparse(x).netloc==urlparse(u).netloc and x.rstrip('/')!=u.rstrip('/')]
        if g: (rd/'gallery_s.html').write_text(LA._rendered(g[0])); m['pages']['gallery_s']=g[0]
        (rd/'meta.json').write_text(json.dumps(m)); print(o,'read',len(h),g[:1],flush=True)
    except Exception as e: print(o,'ERR',str(e)[:80],flush=True); continue
    print(subprocess.run([sys.executable,'../../aggregator/building_photos.py','nyu','--only',o],capture_output=True,text=True).stdout.splitlines()[:1],flush=True)
