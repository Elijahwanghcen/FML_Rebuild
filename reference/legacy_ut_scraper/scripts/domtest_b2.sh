#!/bin/bash
export NODE_PATH=$(npm root -g)
cd "$(dirname "$0")/.."
while read -r backend url name; do
  node extractors/dom_extract.js "$backend" "$url" > "fingerprints/domtest/$name.json" 2>"fingerprints/domtest/$name.err"
  python3 -c "
import json
try:
    d=json.load(open('fingerprints/domtest/$name.json'))
    print('$name:', d['status'], len(d['rows']), 'rows')
except Exception as e: print('$name: parse fail', e)"
  sleep 3
done <<'LIST'
rentcafe_ysi https://www.aurathirty2.com/floorplans b2aura
g5_sniff https://www.missionrockresidential.com/apartments/tx/austin/promontory-point-apartments/floor-plans-interactive-map b2promontory
realpage_sniff https://www.theoaksonchisholmtrail.com/Floor-plans.aspx b2chisholm
jonah_chunk https://troubadourliving.com/floorplans/ b2troubadour
entrata_pp https://www.pointnorthaustin.com/austin/point-north/student/ b2pointnorth
entrata_pp https://www.thewallersymphonysquare.com/austin/the-waller/conventional/ b2waller
LIST
echo B2_DOMTEST_DONE
