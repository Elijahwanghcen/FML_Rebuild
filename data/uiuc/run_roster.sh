#!/bin/bash
set -e
cd ~/FML_rebuild/data/uiuc; python3 build_manual.py | head -1
cd ../../aggregator; python3 merge_candidates.py uiuc | tail -1; python3 select_roster.py uiuc | tail -2
cd ../data/uiuc; python3 gen_resolutions.py
python3 - <<'Q'
import json
r=json.load(open('roster_ranked.json')); res=json.load(open('resolutions.json'))['resolutions']
keep=[x for x in res if x['status']=='KEEP']; names={x['original_name'] for x in keep}
# same-name rows: keep the row whose address matches the KEEP
f=[];seen=set()
for b in sorted(r,key=lambda b:'manual' not in b['source_families']):
    if b['canonical_name'] in names and b['canonical_name'] not in seen: seen.add(b['canonical_name']); f.append(b)
    elif b['canonical_name'] not in names and any(x['original_name']==b['canonical_name'] and x['status']=='ALIAS_TO' for x in res): pass
json.dump(f,open('roster_final.json','w'),indent=1); print('pre-resolution',len(f))
Q
rm -f rejected_rows.json
cd ../../aggregator; python3 apply_resolutions.py uiuc roster_final.json | tail -3; python3 include_pinned.py uiuc 700 | tail -3; python3 ../data/uiuc/fill_add_rows.py | tail -3
cd ../data/uiuc; python3 - <<'Q'
import json
rej=json.load(open('rejected_rows.json')); have={x['name'] for x in rej}
for x in json.load(open('resolutions.json'))['resolutions']:
    if x['status']=='REJECT_PROPERTY_ROW' and x['original_name'] not in have: rej.append(dict(name=x['original_name'],address=x.get('address'),status=x['status'],reason=x['reason']))
json.dump(rej,open('rejected_rows.json','w'),indent=1)
r=json.load(open('roster_final.json')); m={x['name']:x for x in json.load(open('cache/manual_full.json'))}
import sys; sys.path.insert(0,'../../aggregator'); from common import haversine_m
bad=[(b['canonical_name'],round(haversine_m(b['lat'],b['lng'],m[b['canonical_name']]['lat'],m[b['canonical_name']]['lng'])),b['coord_method']) for b in r if b['canonical_name'] in m and m[b['canonical_name']]['lat'] and haversine_m(b['lat'],b['lng'],m[b['canonical_name']]['lat'],m[b['canonical_name']]['lng'])>45]
print(len(r),'rows; position off the city point by >45 m:',bad); print('missing:',[n for n in m if n not in {b['canonical_name'] for b in r}]); print('review:',[b['canonical_name'] for b in r if b.get('coord_review')])
Q
python3 fix_positions.py
python3 unit_notes.py
python3 alias_check.py roster
python3 reddit_credit.py
