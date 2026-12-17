"""avtxt.py: one browser load per availability page in av.tsv -> cache/av/<name>.html/.txt (skips done ones)"""
import subprocess,re,os,sys;sys.path.insert(0,'../../aggregator')
from concurrent.futures import ThreadPoolExecutor
from webtext import to_text
def one(l):
    n,u=l.strip().split('|'); o=f'cache/av/{n}.html'
    if not os.path.exists(o):
        r=subprocess.run(['node','../../aggregator/render.js',u,o],capture_output=True,text=True,timeout=170)
        if not os.path.exists(o): return f'## {n} | {u} | FAIL {r.returncode} {r.stderr[:90]!r}'
    h=open(o,errors='replace').read(); t=' '.join(to_text(h,u,keep_links=False,limit=400000).split()); open(o[:-5]+'.txt','w').write(t)
    fr=[x[:110] for x in re.findall(r'<iframe[^>]+src="([^"]+)"',h) if not re.search(r'google|youtube|vimeo|facebook|doubleclick|recaptcha|about:',x)]
    m=re.findall(r'.{70}\$ ?\d[\d,]{2,}.{50}',t)
    return f'## {n} | {u} | len {len(t)} $ {len(m)} | iframes {fr[:3]}\n   '+'\n   '.join(m[:3])
with ThreadPoolExecutor(4) as ex:
    for r in ex.map(one,open('av.tsv')): print(r,flush=True)
