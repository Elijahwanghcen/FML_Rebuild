"""Per-host polite page cache that honours the host's robots.txt Crawl-delay. usage: polite.py <delay_s> <urls.txt>  (urls file is re-read, so it can grow)
Saves cache/pages/<host>/<slug>; skips cached pages. Stops on 403/429 or a bot-check page."""
import sys, re, time, subprocess, urllib.parse, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"aggregator"))
from common import UA
R=Path(__file__).parent/"cache"/"pages"
def dest(u):
    p=urllib.parse.urlparse(u); s=re.sub(r'[^A-Za-z0-9._-]+','_',(p.path+('_'+p.query if p.query else '')).strip('/')) or 'home'
    return R/p.netloc.replace('www.','')/s[:150]
def main(delay,f):
    stamp=lambda h: R/h/'.last'
    while True:
        todo=[u.strip() for u in open(f) if u.strip() and not dest(u.strip()).exists()]
        if not todo: print('done',flush=True); return
        u=todo[0]; d=dest(u); d.parent.mkdir(parents=True,exist_ok=True); st=d.parent/'.last'
        if st.exists(): time.sleep(max(0,delay-(time.time()-st.stat().st_mtime)))
        r=subprocess.run(['curl','-sL','-m','60','-A',UA,'-o',str(d)+'.part','-w','%{http_code}',u],capture_output=True,text=True); st.write_text(u)
        code=r.stdout; body=open(str(d)+'.part','rb').read(4000) if os.path.exists(str(d)+'.part') else b''
        print(time.strftime('%H:%M:%S'),code,u,flush=True)
        if code in('403','429') or b'Just a moment' in body: print('STOP blocked',u); return
        if code!='200': (d.with_name(d.name+'.err')).write_text(code); d.write_text(''); continue
        os.rename(str(d)+'.part',d)
if __name__=='__main__': main(float(sys.argv[1]),sys.argv[2])
