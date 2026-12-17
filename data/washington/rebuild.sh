#!/bin/zsh
# roster -> build -> price status from the refresh -> Reddit spellings
cd "$(dirname "$0")"; source env.sh; ./run_roster.sh | tail -1; cd ../../aggregator
python3 build_json.py washington roster_enrich.json | grep -E "buildings:|with amen|held"; python3 ../data/washington/post_build.py; python3 reddit_aliases.py washington | tail -1
