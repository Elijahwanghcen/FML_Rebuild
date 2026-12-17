"""dc_add.py: add answered searches to cache/dc_searches.json. stdin lines: name | steps,comma | query | note(optional)"""
import json,sys,os
F='cache/dc_searches.json'; D=json.load(open(F)) if os.path.exists(F) else {}
for l in sys.stdin:
    p=[x.strip() for x in l.rstrip('\n').split(' | ')]
    if len(p)<3: continue
    r=D.setdefault(p[0],{'steps':[],'searches':[],'notes':[]})
    r['steps']=sorted(set(r['steps'])|{s for s in p[1].split(',') if s and s!='-'})
    if p[2]!='-' and p[2] not in r['searches']: r['searches'].append(p[2])
    if len(p)>3 and p[3] not in r['notes']: r['notes'].append(p[3])
json.dump(D,open(F,'w'),indent=1,ensure_ascii=False); print(len(D),sum(len(x['searches']) for x in D.values()))
