#!/bin/bash
# OSU roster: hand review (gen_resolutions.py) of ALL ranked rows replaces select_roster's tier cut.
set -e
cd ~/FML_rebuild/aggregator
python3 select_roster.py ohio_state | tail -2
python3 ../data/ohio_state/gen_resolutions.py
python3 - <<'P'
import json
D='../data/ohio_state/'
r=json.load(open(D+'roster_ranked.json'))
rej={x['original_name'] for x in json.load(open(D+'resolutions.json'))['resolutions'] if x['status']=='REJECT_PROPERTY_ROW'}
f=[b for b in r if b['canonical_name'] not in rej]
json.dump(f,open(D+'roster_final.json','w'),indent=1); print('roster_final (pre-resolution):',len(f))
P
rm -f ../data/ohio_state/rejected_rows.json
python3 apply_resolutions.py ohio_state roster_final.json
python3 include_pinned.py ohio_state 400
python3 ../data/ohio_state/fill_add_rows.py
