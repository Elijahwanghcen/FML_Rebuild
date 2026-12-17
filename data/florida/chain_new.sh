cd /Users/elijahwangchen/FML_rebuild/data/florida
./rebuild_roster.sh > chain_new.log 2>&1
python3 crawl_new.py 'The Crossing at Santa Fe' 'The Mayfair' 'Oak Isle Cottages' 'Creekwood Apartments' 'Linton Oaks' 'Oak Gate Condominiums' >> chain_new.log 2>&1
MAXR=2 python3 -u throttled.py refresh_listings florida --workers 2 --only $(cat ids_new.txt) --patch > refresh17.log 2>&1
echo CHAIN DONE >> chain_new.log
