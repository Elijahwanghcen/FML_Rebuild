# Apartment Store buildings (one list-page read for all), keeping 600 s between requests to that host; then its page queue resumes
export FML_STOP_AT_CHALLENGE=1 FML_ALLOW_HEADED=0
L=cache/pages/apartmentstore.com/.last; while [ $(( $(date +%s) - $(stat -f %m $L) )) -lt 602 ]; do sleep 5; done
while pgrep -f "refresh_listings.py penn_state" >/dev/null; do sleep 5; done
IDS=$(python3 -c "
import json
print(','.join(p['objectID'] for p in json.load(open('listing_config.json'))['properties'] if 'apartmentstore' in json.dumps(p)))")
(cd ../../aggregator; python3 -u refresh_listings.py penn_state --workers 4 --only "$IDS" --patch) > refresh2.log 2>&1
touch $L; nohup python3 polite.py 600 cache/q_aptstore.txt >> cache/q_aptstore.log 2>&1 &
