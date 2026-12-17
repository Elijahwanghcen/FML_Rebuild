"""Plain-fetch probe of building sites without a hand pin: platform marks + visible $ on home and floor-plan pages."""
import json,re,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'../../aggregator')
from webtext import fetch_html,to_text,links
src=open('pins.py').read(); C=Path('cache/peek')
PL={'sightmap':r'sightmap\.com/embed/([a-z0-9]+)','entrata':r'entrata|prospectportal','rentcafe':r'rentcafe|securecafe','knock':r'knockrentals|doorway','leaseleads':r'leaseleads','realpage':r'realpage|onlineleasing|rpfp|LeaseStar','appfolio':r'(\w+)\.appfolio\.com','rentmanager':r'rentmanager|rmwebsvc','jonah':r'jonah|engrain','funnel':r'funnelleasing|nestio','rentpress':r'rentpress|topline','resman':r'resman|myresman','perq':r'perq','buildium':r'managebuilding','weidner':r'weidner'}
def one(b):
    u=b.get('website') or ''
    if not u.startswith('http'): return
    out=[b['canonical_name'],u]
    try:
        h=fetch_html(u,C) or ''
        L=[x for x,t in links(h,u) if re.search(r'floor-?_?plans?|availab|apartments/?$|units|rates|rent\b|pricing',x,re.I) and not re.search(r'\.pdf|facebook|#',x)]
        L=list(dict.fromkeys(L))[:3]; pages=[(u,h)]
        for x in L:
            try: pages.append((x,fetch_html(x,C) or ''))
            except Exception as e: pages.append((x,''))
        for x,hh in pages:
            pl={k:sorted(set(m if isinstance(m,str) else m[0] for m in re.findall(v,hh,re.I)))[:2] for k,v in PL.items() if re.search(v,hh,re.I)}
            t=to_text(hh,x,keep_links=False) if hh else ''
            p=re.findall(r'\$\s?\d[\d,]{2,5}',t)
            out.append(f"   {x[:110]} len={len(hh)} $={len(p)} {p[:3]} {pl}")
    except Exception as e: out.append('   ERR '+str(e)[:80])
    return '\n'.join(out)
R=[b for b in json.load(open('roster_final.json')) if '"'+b['canonical_name']+'"' not in src]
with ThreadPoolExecutor(4) as ex:
    for o in ex.map(one,R):
        if o: print(o,flush=True)
