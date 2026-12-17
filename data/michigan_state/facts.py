import json,sys; sys.path.insert(0,'../../aggregator'); from common import norm_addr
R=json.load(open('roster_ranked.json')); M={m['name'] for m in json.load(open('cand_manual.json'))}; I=json.load(open('cache/parcel_index.json'))
for b in sorted(R,key=lambda b:b['canonical_name'].lower()):
    if b['canonical_name'] in M: continue
    a=b.get('address') or ''; h=I.get(norm_addr(a.split(',')[0])) or []
    print(b['canonical_name'][:40],'|',a.split(', MI')[0][:34],'|',b['dist_campus_m'],'|',b['rating_count'],''.join(f[0] for f in b['source_families']),'|',[(x[4],(x[5] or '')[:28],x[7]) for x in h[:2]],'|',b.get('reddit_threads'))
