cd ~/FML_rebuild/aggregator
python3 -u refresh_listings.py purdue --workers 3 --patch --only "$(cat /private/tmp/claude-501/s/884012345309/scratchpad/ids.txt)" > ../data/purdue/refresh5.log 2>&1
python3 -u refresh_listings.py purdue --workers 3 --retry-failed >> ../data/purdue/refresh5.log 2>&1
cd ../data/purdue && python3 -u photo_finish.py > photos3.log 2>&1
