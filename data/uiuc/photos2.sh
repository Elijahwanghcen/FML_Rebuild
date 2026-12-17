cd ~/FML_rebuild/aggregator; python3 building_photos.py uiuc --max 9 > ../data/uiuc/photos2.log 2>&1; cd ../data/uiuc
cp out/photos.json cache/photos_pool.json; python3 photo_fix.py; rm -f photo_check/sheet_*; python3 photo_sheets.py
