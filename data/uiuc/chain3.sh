cd ~/FML_rebuild/aggregator; python3 refresh_listings.py uiuc --workers 3 > ../data/uiuc/refresh1.log 2>&1; echo refresh $?; tail -4 ../data/uiuc/refresh1.log | cut -c1-500
bash ../data/uiuc/chain2.sh
