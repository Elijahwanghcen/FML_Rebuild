import sys,re,concurrent.futures as cf
sys.path.insert(0,'/Users/elijahwangchen/FML_rebuild/aggregator')
from webtext import fetch_html,to_text,BLOCK
C='/Users/elijahwangchen/FML_rebuild/data/nyu/cache/pages'
def one(u):
    try: h=fetch_html(u,C) or ''
    except Exception as e: return u,0,'ERR '+str(e)[:80]
    t=re.sub(r'\(https?://[^)]*\)','',to_text(h,u)); m=re.search(r'(?is)<title[^>]*>(.*?)</title>',h)
    return u,len(h),('BLOCK? ' if BLOCK.search(h[:3000]) else '')+(m[1].strip()[:80] if m else '-')+' | $'+str(len(re.findall(r'\$\d',t)))+' | '+re.sub(r'\s+',' ',t)[:150]
with cf.ThreadPoolExecutor(5) as ex:
    for r in ex.map(one,[l.split()[0] for l in sys.stdin if l.strip()]): print(*r,sep=' || ',flush=True)
