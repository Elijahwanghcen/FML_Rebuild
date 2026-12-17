import sys,re
sys.path.insert(0,'/Users/elijahwangchen/FML_rebuild/aggregator')
from webtext import fetch_html,to_text,links
u=sys.argv[1]; n=int(sys.argv[2]) if len(sys.argv)>2 else 3000; r=sys.argv[3] if len(sys.argv)>3 else 'auto'
h=fetch_html(u,'/Users/elijahwangchen/FML_rebuild/data/uiuc/cache/peek',**({} if r=='auto' else {'render':r})) or ''
print('##',u,len(h)); print(to_text(h,u,limit=200000)[int(sys.argv[4]) if len(sys.argv)>4 else 0:][:n])
