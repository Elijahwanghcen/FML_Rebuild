#!/bin/bash
D=~/FML_rebuild/data/washington; A=~/FML_rebuild/aggregator; cd $D; source env.sh
echo "== site $(date +%T)"; python3 -u run_site.py || exit 1
cd $A
for s in enrich_amenities enrich_listings build_json; do echo "== $s $(date +%T)"; python3 -u $s.py washington roster_enrich.json || exit 1; done; echo "ENRICH DONE $(date +%T)"
