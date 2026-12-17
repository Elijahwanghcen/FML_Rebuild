#!/bin/zsh
# crawl gaps -> amenities -> listings -> build; shared scrape Chrome, max 3 renders
cd ~/FML_rebuild/data/florida; unset FML_SHARED_BROWSER
date; python3 -u throttled.py run_enrich_site.py > enrich_site4.log 2>&1; tail -1 enrich_site4.log
python3 -u throttled.py enrich_amenities florida roster_enrich.json > enrich_amenities.log 2>&1; tail -2 enrich_amenities.log
python3 -u throttled.py enrich_listings florida roster_enrich.json > enrich_listings.log 2>&1; tail -3 enrich_listings.log
python3 -u throttled.py build_json florida roster_enrich.json > build_json.log 2>&1; tail -5 build_json.log; date; echo CHAIN1 DONE
