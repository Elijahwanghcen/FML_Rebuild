import sys,re; sys.path.insert(0,'/Users/elijahwangchen/FML_rebuild/aggregator')
import webtext; from pathlib import Path; from sitecustomize import blocked; from urllib.parse import urljoin
c=Path('/Users/elijahwangchen/FML_rebuild/data/fiu/cache/peek')
SIG=r'sightmap\.com/embed/\w+|doorway-api|knock\w*\.com|entrata|prospectportal\.com|rentcafe\w*|securecafe\w*|yardi|realpage|onlineleasing|appfolio\.com|leasestar|engrain|jonah|betterbot|leaselabs|g5-|funnelleasing|residentportal|elfsight|showmojo|rentmanager|buildium|tourbuilder|leaseleads|data-ll-floor'
for u in sys.argv[1:]:
    if blocked(u): print('BLOCKED',u); continue
    h=webtext.fetch_html(u,c) or ''; t=webtext.to_text(h,u,keep_links=False,limit=200000)
    pr=[' '.join(t[max(0,m.start()-50):m.end()+20].split()) for m in re.finditer(r'\$\s?\d[\d,]{2,}',t)]
    print('==',u,len(h),'prices',len(pr),pr[:4],'| sig',sorted(set(x.lower() for x in re.findall(SIG,h,re.I)))[:8])
    L={urljoin(u,m) for m in re.findall(r'href=["\']([^"\'#]+)',h) if re.search(r'floor|plan|rate|avail|unit|apply|lease',m,re.I) and not re.search(r'\.(css|js)',m)}
    print('   links',sorted(L)[:8])
