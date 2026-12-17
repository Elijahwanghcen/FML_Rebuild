"""guarded fetch helper: python3 get.py <cache name> <url> [...]  -> cache/mgr/<name>__<n>.html"""
import guard; guard.install()
import sys,time,re; from pathlib import Path; import common
D=Path(__file__).parent/'cache/mgr'; D.mkdir(parents=True,exist_ok=True)
def get(name,url,fresh=False):
    f=D/(name+'.html')
    if f.exists() and not fresh: return f.read_text()
    h=common.http_get(url,timeout=40); f.write_text(h); time.sleep(1.2); return h
if __name__=='__main__':
    for a in sys.argv[1:]:
        n,u=a.split('=',1)
        try: print(n,len(get(n,u)))
        except Exception as e: print(n,'ERR',str(e)[:100])
