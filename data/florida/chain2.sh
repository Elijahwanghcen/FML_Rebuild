#!/bin/zsh
cd ~/FML_rebuild/data/florida; unset FML_SHARED_BROWSER; date
python3 -u throttled.py refresh_listings florida --workers 3 > refresh1.log 2>&1; tail -4 refresh1.log | cut -c1-300
python3 -u throttled.py refresh_listings florida --workers 3 --retry-failed > refresh2.log 2>&1; tail -4 refresh2.log | cut -c1-300; date; echo CHAIN2 DONE
