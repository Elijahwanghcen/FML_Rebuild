"""Own-site buildings, no LLM (shared token limit 2026-12-15): hand-vetted alias map on list strings + the phrase rules of amenities_manager.py on the prose of every saved page."""
import json,os,sys
sys.path.insert(0,'../../aggregator')
from enrich_amenities import ALIAS,TERMS,LAYER,list_items,norm_string,qualifier
from enrich_site import slugify
from amenities_manager import main_text,scan
own=json.load(open('cache/roster_own.json')); keep={b['canonical_name'] for b in json.load(open('roster_final.json'))}; N=[]
for b in own:
    n=b['canonical_name']; s=slugify(n); mp=f'raw/{s}/meta.json'
    if n not in keep or not os.path.exists(mp): continue
    m=json.load(open(mp)); found={}; pages=[]
    for k in sorted(m['pages'],key=lambda k:(not k.startswith('amen'),k!='home',k)):
        f=f'raw/{s}/{k}.html'
        if not os.path.exists(f): continue
        h=open(f,errors='replace').read(); u=m['pages'][k]; pages.append(k)
        for it in list_items(h):
            for t in ALIAS.get(norm_string(it),[]):
                if t in TERMS and t not in found: found[t]={'status':qualifier(it),'evidence':it[:140],'evidence_type':'stated','source_url':u,'method':'alias_map'}
        try: scan(main_text(h),u,found)
        except Exception as e: print(s,k,repr(e)[:80])
    json.dump({'slug':s,'amenities':found,'features':{L:sorted(t for t in found if LAYER.get(t)==L) for L in('apartment','community','premium')},'n':len(found),'pages_read':pages,'method':'deterministic (amenities_own.py)'},open(f'raw/{s}/amenities.json','w'),indent=1); N.append((len(found),n))
N.sort(); print(len(N),'median',N[len(N)//2][0],'low',N[:14])
