#!/bin/zsh
# One Reddit queue for all 3 campuses (main session, 12-14). Cool down, then run serially under the profile lock.
cd ~/FML_rebuild/aggregator
export NODE_PATH=$(npm root -g)
echo "cooldown start $(date)"; sleep 120
until mkdir ~/.fml_reddit_profile.lock 2>/dev/null; do sleep 30; done
trap 'rmdir ~/.fml_reddit_profile.lock' EXIT
echo "lock taken $(date)"
run() { echo "== $* $(date)"; node reddit_fetch.js "$@"; rc=$?; echo "exit $rc $(date)"; [ $rc -eq 5 ] && { echo QUEUE_STOPPED_RATE_LIMIT; exit 5; }; g=$((60 + RANDOM % 121)); echo "campus gap ${g}s"; sleep $g; }
run ../data/ohio_state/cache/reddit_corpus.json OSU,Columbus "apartment recommendations|best apartments|where to live|off campus housing|north campus apartment|old north apartment|short north apartment|campus apartment|apartments to avoid|worst landlord|landlord recommendations|cheap apartment|quiet apartment|grad student apartment|which apartment|housing advice|apartment review|condo|student housing|lane avenue apartments|university district apartment|Buckeye Real Estate|North Steppe|Pella" 140
run ../data/arizona_state/cache/reddit_corpus.json ASU "apartment recommendations|best apartments|where to live|off campus housing|apache apartment|tempe apartment|mill avenue apartment|condo|apartments to avoid|worst apartment|housing advice|cheap apartment|quiet apartment|private dorm|apartment review|which apartment|student housing|lease" 120
run ../data/arizona_state/cache/reddit_corpus.json phoenix "ASU apartment|Tempe apartment|Tempe student housing|apartments near ASU" 30
run ../data/ucf/cache/reddit_corpus.json orlando "UCF apartment|near UCF apartments|UCF housing|student apartments UCF" 70
echo "QUEUE_DONE $(date)"
