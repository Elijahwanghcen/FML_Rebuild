"""NYU-only merge: the hand list is already one row per building (address checked against city records), so rows merge only on the
same street address. The shared clusterer would join neighbours ("24 Fifth" ~ "20 Fifth", Newport towers, the Heritage houses)."""
import sys,json
from collections import defaultdict
from pathlib import Path
D=Path(__file__).resolve().parent; sys.path.insert(0,str(D.parents[1]/'aggregator'))
import merge_candidates as M
from common import norm_addr
def cluster(cfg,rows):
    by=defaultdict(list)
    for r in rows: r['_n']=r['name'].lower(); r['_a']=norm_addr(r.get('address') or ''); by[r['_a'] or r['name']].append(r)
    for k,v in by.items():
        if len(v)>1: print('merged',k,[x['name'] for x in v])
    return list(by.values())
M.cluster=cluster
if __name__=='__main__':
    M.UNIT=__import__('re').compile(r'(?!x)x')   # its unit pattern cuts 'The Westminster' to 'The Westmin'
    M.main('nyu'); p=D/'roster_merged.json'; R=json.loads(p.read_text()); C={x['name']:x for x in json.load(open(D/'cand_manual.json'))}
    for b in R:
        x=C.get(b['canonical_name'])
        if not x: print('name changed:',b['canonical_name']); continue
        b['aliases']=sorted(set(b['aliases'])|set(x['aliases'])); b['building_type']=x['type']
    p.write_text(json.dumps(R,indent=1)); print(len(R),'no area:',[b['canonical_name'] for b in R if not b['neighborhood']],'rejected',[ (r['name'],r['reason']) for r in json.load(open(D/'cand_rejected.json'))])
    res=[dict(original_name=b['canonical_name'],status='KEEP',canonical_name=b['canonical_name'],website_url=C[b['canonical_name']]['url'],reason='hand list, address checked against city record',aliases_add=C[b['canonical_name']]['aliases']) for b in R]
    json.dump({'resolutions':res},open(D/'resolutions.json','w'),indent=1)
