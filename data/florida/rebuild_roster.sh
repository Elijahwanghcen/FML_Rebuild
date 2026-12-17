#!/bin/zsh
# roster_ranked.json -> roster_enrich.json, every hand step in order
set -e
cd ~/FML_rebuild/data/florida; python3 prep_roster.py; python3 make_resolutions.py; python3 geo_adds.py; python3 holds.py
cd ../../aggregator; python3 apply_resolutions.py florida roster_final.json | cut -c1-200
cd ../data/florida; python3 fix_types.py roster_final.json
cd ../../aggregator; python3 include_pinned.py florida 400
cd ../data/florida; python3 fix_types.py roster_final.json roster_enrich.json
