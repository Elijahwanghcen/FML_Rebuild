#!/bin/bash
cd ~/FML_rebuild/aggregator
until grep -q "^DONE" ../data/purdue/enrich_site.log; do sleep 5; done
echo "[site] second pass"; python3 -u enrich_site.py purdue roster_enrich.json
echo "[portal]"; python3 ../data/purdue/portal_pages.py
echo "[amenities]"; python3 -u enrich_amenities.py purdue roster_enrich.json
echo "[listings]"; python3 -u enrich_listings.py purdue roster_enrich.json
echo "[chain1 finished]"
