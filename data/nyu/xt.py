"""xt.py URL regex [-r] [before after max]: the exact text text_rows works on (live)"""
import sys,re;sys.path.insert(0,'../../aggregator')
import listing_adapters as LA, listing_adapters_extra as X
a=[x for x in sys.argv[1:] if x!='-r']; b,c,n=[int(x) for x in a[2:5]+['80','250','3'][len(a[2:5]):]]
t,h=X._page_text(a[0],{'fetch':'render' if '-r' in sys.argv else 'http'}); ms=list(re.finditer(a[1],t)); print('#',a[0],len(h),len(t),len(ms)); last=-1
for m in ms:
    if m.start()<last: continue
    if n<=0: break
    n-=1; last=m.start()+c; print('>>',t[max(0,m.start()-b):last])
