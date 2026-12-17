"""look.py slug,slug : from saved pages: $ contexts, plan words, links that look like units/pricing"""
import sys,re,glob,os; sys.path.insert(0,'../../aggregator')
from webtext import to_text
for s in sys.argv[1].split(','):
    fs=sorted(glob.glob(f'raw/{s}/*.html')) or sorted(glob.glob(f'raw_before_reread/{s}/*.html')); print('\n##',s,[f.split('/')[-1][:-5] for f in fs]); seen=set(); L=set()
    for f in fs:
        h=open(f,errors='replace').read(); t=' '.join(to_text(h,'http://x/',keep_links=False,limit=90000).split()); k=0; e=0
        for m in re.finditer(r'\$\s?\d{3}|\$\s?\d,\d{3}',t):
            if m.start()<e: continue
            c=t[max(0,m.start()-90):m.end()+70]; e=m.end()+70
            if c in seen: continue
            seen.add(c); k+=1
            if k<=4: print('  $',f.split('/')[-1][:10],'|',c)
        L|={x[:110] for x in re.findall(r'(?:href|src)="([^"]+)"',h) if re.search(r'floor|avail|vacan|/unit|rate|pric|appfolio|managebuilding|rentcafe|entrata|sightmap|knock|rentmanager|showmojo|buildium|yardi|realpage|apply',x,re.I) and not re.search(r'\.(css|js|png|jpe?g|svg|woff)|fonts',x)}
    print('  L',sorted(L)[:12])
