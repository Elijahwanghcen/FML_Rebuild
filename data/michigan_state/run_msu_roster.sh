#!/bin/bash
# Michigan State roster: hand review (gen_resolutions.py) of ALL ranked rows replaces select_roster's tier cut.
set -e
cd ~/FML_rebuild/data/michigan_state && python3 build_manual.py | tail -1 | cut -c1-200
cd ~/FML_rebuild/aggregator
python3 merge_candidates.py michigan_state | tail -3
python3 select_roster.py michigan_state | tail -1
python3 ../data/michigan_state/split_merged.py
python3 ../data/michigan_state/gen_resolutions.py
rm -f ../data/michigan_state/rejected_rows.json
python3 apply_resolutions.py michigan_state roster_final.json
python3 include_pinned.py michigan_state 400
cd ../data/michigan_state && python3 fix_roster.py && python3 reddit_credit.py
