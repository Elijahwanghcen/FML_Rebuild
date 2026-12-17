"""Print each licence row with its web evidence (manager site / AppFolio / directory) for the hand review."""
import json,sys,re
from pathlib import Path
D=Path(__file__).resolve().parent; sys.path.insert(0,str(D.parents[1]/'aggregator')); sys.path.insert(0,str(D))
from run_merge import key
ev=json.load(open(D/'cache/address_evidence.json')); L=json.load(open(D/'cand_manual.json')); M=json.load(open(D/'roster_merged.json'))
named={key(b['address']):b for b in M}
for x in sorted(L,key=lambda x:-x['units']):
    k=key(x['address']); e=ev.get(k,{}); b=named.get(k,{}); n=b.get('canonical_name','?')
    s={w:(v if isinstance(v,str) else len(v)) for w,v in e.items()}
    print(x['address'].split(',')[0],'|',x['units'],'|',(x.get('manager_domain') or '-')[:20],'|','' if re.match(r'\d',n) else n[:24],'|',''.join(f[0] for f in b.get('source_families',[])),'|','; '.join(f"{w[:14]}:{str(v).split('//')[-1].split('/',1)[-1][:30]}" for w,v in s.items())[:120])
