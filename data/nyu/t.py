"""t.py URL regex [before] [after] [max] [-r]: page text (as text_rows sees it) around each match"""
import sys,re;sys.path.insert(0,'../../aggregator')
from webtext import fetch_html,to_text
a=[x for x in sys.argv[1:] if x!='-r']; h=fetch_html(a[0],'cache/pages',**({'render':'always'} if '-r' in sys.argv else {})) or ''
t=' '.join(to_text(h,keep_links=False,limit=400000).split()); ms=list(re.finditer(a[1],t)); b,c,n=[int(x) for x in (a[2:5]+['100','400','3'][len(a[2:5]):])]
print('#',a[0],len(h),len(t),'matches',len(ms)); last=-1
for m in ms:
    if m.start()<last: continue
    if n<=0: break
    n-=1; last=m.start()+c; print('>>',t[max(0,m.start()-b):last])
