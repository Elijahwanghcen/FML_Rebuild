#!/bin/zsh
cd ~/FML_rebuild/aggregator
export NODE_PATH=$(npm root -g)
sleep 600
until mkdir ~/.fml_reddit_profile.lock 2>/dev/null; do sleep 30; done
trap 'rmdir ~/.fml_reddit_profile.lock' EXIT
node reddit_fetch.js ../data/ucf/cache/reddit_corpus.json orlando "UCF apartment|near UCF apartments|UCF housing|student apartments UCF" 25
