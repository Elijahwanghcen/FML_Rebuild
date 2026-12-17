#!/bin/zsh
cd ~/FML_rebuild/data/florida
while ! grep -q "^DONE" photos3.log; do pgrep -f photos_round3.py >/dev/null || break; sleep 10; done
cp out/units_2026-12-15.json /tmp/units_before_full.json
MAXR=3 python3 -u throttled.py refresh_listings florida --workers 4 > refresh12.log 2>&1
python3 sheets.py plans > sheets_plans.log 2>&1
echo CHAIN3 DONE
