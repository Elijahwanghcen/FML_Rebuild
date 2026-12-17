import sys,re,glob,os; sys.path.insert(0,'../../aggregator')
from webtext import to_text
n=int(sys.argv[1])
for a in sys.argv[2:]:
    s,pg,*kw=a.split('|'); f=f'raw/{s}/{pg}.html'
    if not os.path.exists(f): f=f'raw_before_reread/{s}/{pg}.html'
    if not os.path.exists(f): print('## none',a); continue
    t=' '.join(to_text(open(f,errors='replace').read(),'http://x/',keep_links=False,limit=200000).split()); i=max(0,t.find(kw[0])-60) if kw else 0
    print('##',s,pg,len(t),'|',t[i:i+n],'\n')
