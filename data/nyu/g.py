"""g.py URL [chars] [offset] [-r] : cached page text for reading by eye (plain HTTP, then shared scrape Chrome)."""
import sys; sys.path.insert(0,'/Users/elijahwangchen/FML_rebuild/aggregator')
from webtext import fetch_html,to_text
a=[x for x in sys.argv[1:] if x!='-r']
u=a[0]; n=int(a[1]) if len(a)>1 else 6000; o=int(a[2]) if len(a)>2 else 0
h=fetch_html(u,'/Users/elijahwangchen/FML_rebuild/data/nyu/cache/pages',render='always' if '-r' in sys.argv else 'auto') or ''
t=to_text(h,u); print(len(h),len(t)); print(t[o:o+n])
