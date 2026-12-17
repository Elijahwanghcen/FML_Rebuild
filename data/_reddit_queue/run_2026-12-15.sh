#!/bin/zsh
# One serial Reddit queue for UF, UIUC, UMN, Purdue, FIU (main session, 12-15). Start only after Elijah confirms the login.
cd ~/FML_rebuild/aggregator
export NODE_PATH=$(npm root -g)
until mkdir ~/.fml_reddit_profile.lock 2>/dev/null; do sleep 30; done
trap 'rmdir ~/.fml_reddit_profile.lock' EXIT
echo "lock taken $(date)"
run() { echo "== $* $(date)"; node reddit_fetch.js "$@"; rc=$?; echo "exit $rc $(date)"; [ $rc -ne 0 ] && { echo "QUEUE_STOPPED rc=$rc"; exit $rc; }; g=$((60 + RANDOM % 121)); echo "campus gap ${g}s"; sleep $g; }
G="apartment recommendations|best apartments|where to live|off campus housing|apartments to avoid|worst apartment|worst landlord|housing advice|cheap apartment|quiet apartment|grad student apartment|which apartment|apartment review|student housing|condo"
run ../data/florida/cache/reddit_corpus.json ufl "$G|midtown apartment|sorority row apartment|Archer Road apartment|SW 20th Ave apartment|Butler Plaza apartment|downtown Gainesville apartment" 120
run ../data/florida/cache/reddit_corpus.json GNV "UF student apartment|apartment recommendations|apartments to avoid" 30
run ../data/uiuc/cache/reddit_corpus.json UIUC "$G|private certified housing|Green Street apartment|Urbana apartment|JSM|Green Street Realty|Campustown apartment|co-op" 120
run ../data/minnesota/cache/reddit_corpus.json uofmn "$G|Dinkytown apartment|Stadium Village apartment|Como apartment|Prospect Park apartment|Marcy Holmes apartment|West Bank apartment|co-op" 120
run ../data/purdue/cache/reddit_corpus.json Purdue "$G|Chauncey apartment|West Lafayette apartment|Lafayette apartment|Discovery Park apartment|Granite|co-op" 120
run ../data/fiu/cache/reddit_corpus.json FIU "$G|Sweetwater apartment|apartments near FIU|Doral apartment|Fontainebleau apartment|Westchester apartment" 120
run ../data/fiu/cache/reddit_corpus.json Miami "FIU apartment|apartments near FIU|FIU student housing" 30
echo "QUEUE_DONE $(date)"
