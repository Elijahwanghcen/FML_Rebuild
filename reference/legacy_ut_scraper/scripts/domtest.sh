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
entrata_pp https://www.quartersoncampus.com/graysonhouse/austin/grayson/student/ q_grayson
entrata_pp https://www.1883atx.com/austin/1883-at-cameron/student/ x1883
landmark https://thestandardaustin.landmark-properties.com/floorplans/ standard
rambler_lvbode https://www.rambleratx.com/floorplans/ rambler
sinclair_wp https://thesinclairut.com/floor-plans/ sinclair
repli360 https://www.sabinaaustin.com/floor-plans sabina
repli360 https://www.marqonburnet.com/floor-plans marq
jonah_fp https://sonderyaustin.com/floorplans/ sondery
yugo https://yugo.com/en-us/global/united-states-of-america/austin-tx/yugo-austin-rio yugo
ion_wp https://ion-austin.com/rates-floorplans/ ion
villas_wp https://www.villasonguadalupe.com/floor-plans/ villas
LIST
echo BATCH_DONE
