#!/bin/bash
# UW roster: hand rule (STATUS.md) replaces select_roster's tier cut. Re-run after any change in decisions.py.
set -e
D=~/FML_rebuild/data/washington; cd $D; source env.sh
python3 build_roster.py; python3 coord_fix.py; cd ~/FML_rebuild/aggregator; python3 select_roster.py washington | tail -2
python3 - <<'P'
import json
D='../data/washington/'; r=json.load(open(D+'roster_ranked.json')); m={b['canonical_name'] for b in json.load(open(D+'roster_merged.json'))}
print('ranked',len(r),'lost',m-{b['canonical_name'] for b in r})
for b in r: b['coord_method']='registration_or_google_point+footprint_centroid'
rej={x['original_name'] for x in json.load(open(D+'resolutions.json'))['resolutions'] if x['status']=='REJECT_PROPERTY_ROW'}
json.dump(r,open(D+'roster_final.json','w'),indent=1)
P
rm -f ../data/washington/rejected_rows.json
python3 apply_resolutions.py washington roster_final.json | tail -4
python3 include_pinned.py washington 500 | tail -2
python3 ~/FML_rebuild/data/washington/credit_fix.py
python3 ~/FML_rebuild/data/washington/auto_hold.py
