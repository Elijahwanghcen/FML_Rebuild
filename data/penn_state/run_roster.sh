#!/bin/bash
# Penn State roster: hand master list (build_manual.py) + decision on every other candidate (gen_resolutions.py) replaces select_roster's tier cut.
set -e
cd ~/FML_rebuild/aggregator
python3 ../data/penn_state/build_manual.py | tail -2 | cut -c1-200
python3 merge_candidates.py penn_state | tail -2
python3 select_roster.py penn_state | tail -1
python3 ../data/penn_state/split_manual.py
python3 ../data/penn_state/gen_resolutions.py
rm -f ../data/penn_state/rejected_rows.json
python3 apply_resolutions.py penn_state roster_final.json | tail -6
python3 include_pinned.py penn_state 400 | tail -3
(cd ../data/penn_state && python3 fix_positions.py)
(cd ../data/penn_state && python3 fix_reddit_threads.py roster_final.json)
(cd ../data/penn_state && python3 fix_types.py)
