#!/bin/zsh
cd ~/FML_rebuild/aggregator
export NODE_PATH=$(npm root -g)
until mkdir ~/.fml_reddit_profile.lock 2>/dev/null; do sleep 30; done
trap 'rmdir ~/.fml_reddit_profile.lock' EXIT
node reddit_fetch.js ../data/ucf/cache/reddit_corpus.json ucf "apartment recommendations|best apartments|where to live|alafaya apartment|apartments to avoid|worst apartment|housing advice|cheap apartment|condo|off campus housing|apartment review|which apartment|townhome|shuttle apartment|quiet apartment|sophomore housing|oviedo apartment|waterford lakes apartment" 130
node reddit_fetch.js ../data/ucf/cache/reddit_corpus.json orlando "UCF apartment|near UCF apartments|UCF housing|student apartments UCF" 40
