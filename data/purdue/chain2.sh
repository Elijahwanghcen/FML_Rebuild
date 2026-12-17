cd ~/FML_rebuild/aggregator
python3 -u refresh_listings.py purdue --workers 3 > ../data/purdue/refresh.log 2>&1
python3 -u refresh_listings.py purdue --workers 3 --retry-failed >> ../data/purdue/refresh.log 2>&1
echo DONE >> ../data/purdue/refresh.log
