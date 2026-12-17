#!/bin/bash
# Purdue roster: hand review (gen_resolutions.py) of ALL ranked rows replaces select_roster's tier cut.
set -e
cd ~/FML_rebuild/aggregator
python3 merge_candidates.py purdue | tail -3
python3 select_roster.py purdue | tail -1
python3 ../data/purdue/split_merged.py
python3 ../data/purdue/gen_resolutions.py
rm -f ../data/purdue/rejected_rows.json
python3 apply_resolutions.py purdue roster_final.json
python3 include_pinned.py purdue 400
cd ../data/purdue && python3 fix_types.py roster_final.json roster_enrich.json   # kind_of guesses condo / student from names; real types from the sites
python3 fix_reddit_threads.py roster_final.json roster_enrich.json   # partial names ("village" -> 8 buildings)
