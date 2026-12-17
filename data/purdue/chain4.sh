cd ~/FML_rebuild/aggregator; R=../data/purdue
python3 -u refresh_listings.py purdue --workers 3 --patch --only "$(cat /private/tmp/claude-501/s/884012345309/scratchpad/ids.txt)" > $R/refresh2.log 2>&1
python3 -u refresh_listings.py purdue --workers 3 --retry-failed >> $R/refresh2.log 2>&1
python3 build_json.py purdue roster_enrich.json > $R/build.log 2>&1; echo DONE >> $R/refresh2.log
cd ../data/purdue; python3 -W ignore photo_finish.py > photos2.log 2>&1; echo DONE >> photos2.log
