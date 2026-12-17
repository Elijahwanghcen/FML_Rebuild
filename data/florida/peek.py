import sys,re; sys.path.insert(0,'/Users/elijahwangchen/FML_rebuild/aggregator')
from common import campus
from webtext import fetch_html,to_text
c=campus('florida'); D=c['dir']/'cache'/'verify'; D.mkdir(exist_ok=True,parents=True)
pat=re.compile(sys.argv[1],re.I)
for u in sys.argv[2:]:
    h=fetch_html(u,D) or ''; t=to_text(h) if h else ''
    print('##',u,len(h)); out=[]
    for m in pat.finditer(t): out.append(re.sub(r'\s+',' ',t[max(0,m.start()-60):m.end()+60]))
    for o in out[:7]: print('  -',o)
