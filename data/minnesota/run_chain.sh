#!/bin/bash
D=~/FML_rebuild/data/minnesota; A=~/FML_rebuild/aggregator
cd $D; echo "== site $(date +%T)"; python3 -u run_site.py || exit 1
cd $A
for s in enrich_amenities enrich_listings build_json; do echo "== $s $(date +%T)"; python3 -u $s.py minnesota roster_enrich.json || exit 1; done
cd $D; echo "== pins $(date +%T)"; cp listing_config.json listing_config_auto.json; python3 pins.py apply
cd $A; echo "== refresh $(date +%T)"; python3 -u refresh_listings.py minnesota --workers 3 > $D/refresh1.log 2>&1; echo "refresh rc $?"
echo "CHAIN DONE $(date +%T)"
