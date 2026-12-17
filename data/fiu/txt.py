import sys,re; sys.path.insert(0,'/Users/elijahwangchen/FML_rebuild/aggregator')
import webtext; from pathlib import Path; from sitecustomize import blocked
c=Path('/Users/elijahwangchen/FML_rebuild/data/fiu/cache/peek'); u,pat,a,b=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
if blocked(u): sys.exit('BLOCKED')
t=webtext.to_text(webtext.fetch_html(u,c) or '',u,keep_links=False,limit=400000); m=re.search(pat,t,re.I); i=m.start() if m else 0
print('==',u,len(t),i); print(re.sub(r'\s*\n\s*',' / ',t[max(0,i-a):i+b]))
