cd ~/FML_rebuild/data/uiuc
./run_roster.sh > run_roster.log 2>&1; echo roster $?
python3 write_raw.py | head -1
python3 gen_config.py > gen_config.log 2>&1; echo gen $?
python3 merge_pins.py
cd ../../aggregator; python3 refresh_listings.py uiuc --workers 3 > ../data/uiuc/refresh1.log 2>&1; echo refresh $?
tail -5 ../data/uiuc/refresh1.log | cut -c1-600
