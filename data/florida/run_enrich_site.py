"""enrich_site for florida that survives one site's timeout: own sites first (full crawl), then single pages of realtors and locators."""
import json,re,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
D=Path(__file__).resolve().parent; sys.path.insert(0,str(D.parents[1]/'aggregator'))
import enrich_site as E
from common import campus
from webtext import fetch_html
cfg=campus('florida'); R=json.load(open(D/'roster_enrich.json'))
ONE=re.compile(r'condosingainesville|savvygainesville|gatorrentals|swamprentals|gideonproperty|desimonerentals|housing\.ufl')
W=[b for b in R if b.get('website')]; A=[b for b in W if not ONE.search(b['website'])]; B=[b for b in W if ONE.search(b['website'])]
print(len(R),'rows',len(A),'own sites',len(B),'single pages',flush=True)
def one(b):
    for i in (1,2):
        try: m=E.crawl(cfg,b); print(m['slug'],m['status'],sorted(m['pages']),m['platforms'],flush=True); return
        except Exception as e: print('ERR',i,b['canonical_name'],type(e).__name__,str(e)[:110],flush=True)
def small(b):
    s=E.slugify(b['canonical_name']); rd=D/'raw'/s; rd.mkdir(parents=True,exist_ok=True)
    if (rd/'meta.json').exists(): return
    try: h=fetch_html(b['website'],D/'cache'/'site'/s)
    except Exception as e: print('ERR',s,str(e)[:80],flush=True); return
    ok=bool(h) and len(E.to_text(h,b['website']))>300
    if ok: (rd/'home.html').write_text(h)
    (rd/'meta.json').write_text(json.dumps({'slug':s,'seed':b['website'],'pages':{'home':b['website']} if ok else {},'platforms':sorted(set(E.fingerprint(h))) if ok else [],'status':'ok' if ok else 'blocked_or_empty'},indent=1)); print(s,ok,flush=True)
with ThreadPoolExecutor(3) as ex: list(ex.map(one,A))
with ThreadPoolExecutor(3) as ex: list(ex.map(small,B))
print('DONE')
