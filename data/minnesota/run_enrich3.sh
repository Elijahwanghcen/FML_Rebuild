#!/bin/bash
# after the 12-15 02:25-02:35 network drop: wait for the running crawl, re-crawl every building read in that window, then go on
cd ~/FML_rebuild/data/minnesota
python3 -u run_site.py || exit 1
cd ~/FML_rebuild/aggregator
for s in enrich_amenities enrich_listings build_json; do echo "== $s $(date +%T)"; python3 -u $s.py minnesota roster_enrich.json || exit 1; done; echo "ENRICH DONE $(date +%T)"
