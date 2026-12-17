"""run_site.py: enrich_site for NYU. No guessed page addresses: only pages that a page of the site links to (guesses such as
/floor-plans.aspx and /floorplans/ got sites to refuse us). 4 threads."""
import sys;sys.path.insert(0,'../../aggregator')
import enrich_site as E, json
from urllib.parse import urlparse
known=set(); N=lambda u:u.split('#')[0].rstrip('/')
for b in json.load(open('roster_enrich.json')): known|={N(u) for u in [b.get('website'),*(b.get('other_urls') or [])] if u}; known|={N(u.split('?')[0]) for u in [b.get('website')] if u}
_l,_f,_T=E.links,E.fetch_html,E.ThreadPoolExecutor
def links(*a,**k): r=list(_l(*a,**k)); known.update(N(u) for u,_ in r); return r
E.links=links; E.fetch_html=lambda u,*a,**k: _f(u,*a,**k) if N(u) in known else None
E.ThreadPoolExecutor=lambda n: _T(4)
E.main('nyu')
