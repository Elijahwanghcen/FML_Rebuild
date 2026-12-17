#!/bin/bash
# UMN roster: hand review (gen_resolutions.py, all ranked rows) replaces select_roster's tier cut. Re-run after any new discovery source.
set -e
cd ~/FML_rebuild/data/minnesota; python3 norm_addrs.py; python3 run_merge.py | tail -1
python3 coord_fix.py; cd ~/FML_rebuild/aggregator; python3 select_roster.py minnesota | tail -2
python3 ../data/minnesota/gen_resolutions.py | cut -c1-300
python3 - <<'P'
import json
D='../data/minnesota/'
r=json.load(open(D+'roster_ranked.json'))
rej={x['original_name'] for x in json.load(open(D+'resolutions.json'))['resolutions'] if x['status']=='REJECT_PROPERTY_ROW'}
f=[b for b in r if b['canonical_name'] not in rej]
json.dump(f,open(D+'roster_final.json','w'),indent=1); print('roster_final (pre-resolution):',len(f))
P
rm -f ../data/minnesota/rejected_rows.json
python3 apply_resolutions.py minnesota roster_final.json
python3 ../data/minnesota/fix_types.py
python3 include_pinned.py minnesota 400
