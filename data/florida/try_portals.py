import sys,re,json; sys.path.insert(0,'../../aggregator')
import throttled_lib as _t  # caps renders at 3
import listing_adapters as LA, listing_adapters_extra as X
from concurrent.futures import ThreadPoolExecutor
def go(be,u,p=None):
    try: r=LA._run({'backend':be,'url':u,'params':p or {}}); r=r[0] if isinstance(r,tuple) else r
    except Exception as e: return None,str(e)[:60]
    q=[x for x in r if x.get('base_rent') not in('',None)]
    return r,(len(r),len(q),sorted({int(float(x['base_rent'])) for x in q})[:4],[str(x['unit_or_floorplan_label'])[:24] for x in r[:2]])
def ent(h):
    out=[]
    try: t=LA._rendered(f'https://{h}/')
    except Exception as e: return h,['ERR '+str(e)[:50]]
    L=sorted(set(re.findall(r'(?:https?:)?//[\w.-]+/[\w-]+/[\w-]+/(?:student|conventional)/?(?=["\'?])',t)))
    for l in L[:4]:
        l='https:'+l[l.index('//'):]
        for be in('entrata_pp','entrata_fp_cards','entrata_space_cards'):
            r,s=go(be,l); 
            if r and s[1]: out.append((l,be,s)); break
        else: out.append((l,'none',s))
    return h,out or [f'no links, {len(t)} chars']
if __name__=='__main__':
    H='entrata.lyonscorner.com huboncampusgainesvilleuniversity.prospectportal.com huboncampusgainesville3rdave.prospectportal.com entratasnipit.hideawaygainesville.com entrata.therowuf.com entrata.therowuf.net entrata.therowgainesville.net legacyatthestandard.prospectportal.com uforagainesville.prospectportal.com'.split()
    G=[('g5_sniff',u) for u in('https://goaquaapartments.com/','https://www.treehousevillage.com/','https://huntersrungainesville.com/','https://thereserveatkanapaha.com/')]
    with ThreadPoolExecutor(3) as ex:
        for h,o in ex.map(ent,H): print(h,*o,sep='\n   ',flush=True)
