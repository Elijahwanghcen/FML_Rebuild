cd ~/FML_rebuild/data/uiuc
python3 write_listings.py; python3 amenities_manager.py | cut -c1-300; python3 amenities_own.py | cut -c1-200; python3 photos_prep.py
cd ../../aggregator; python3 build_json.py uiuc | head -9
python3 building_photos.py uiuc > ../data/uiuc/photos.log 2>&1; tail -3 ../data/uiuc/photos.log | cut -c1-400
python3 ../data/uiuc/photo_sheets.py
