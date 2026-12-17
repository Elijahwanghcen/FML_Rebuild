"""Alias keys as the site reads them (normalizeName): repeats inside a building are removed from roster_final.json; a key on two buildings is an error.
python3 alias_check.py roster | built   (built = out/buildings.json, after build_json.py and reddit_aliases.py; read only)"""
import json,sys
sys.path.insert(0,'../../aggregator')
from reddit_aliases import site_key
built=sys.argv[1:]==['built']; f='out/buildings.json' if built else 'roster_final.json'
B=json.load(open(f)); own={}; rep=[]
for b in B:
    seen={site_key(b['canonical_name'])}; keep=[]
    for a in b.get('aliases') or []:
        k=site_key(a)
        if k in seen: rep.append((b['canonical_name'],a)); continue
        seen.add(k); keep.append(a)
    if not built: b['aliases']=keep
    for k in seen: own.setdefault(k,[]).append(b['canonical_name'])
if not built: json.dump(B,open(f,'w'),indent=1,ensure_ascii=False)
two={k:v for k,v in own.items() if len(v)>1}
print('alias check',f,'| repeats',rep,'| on two buildings',two)
if two or (built and rep): sys.exit(1)
