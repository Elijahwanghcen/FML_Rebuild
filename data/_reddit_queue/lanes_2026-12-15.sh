#!/bin/zsh
# One lane (one tab) per campus, all at once, total speed set by ~/.fml_reddit_gate.json (Elijah, 12-15). usage: lanes_2026-12-15.sh <slug> <start delay s>
cd ~/FML_rebuild/aggregator
export NODE_PATH=$(npm root -g) FML_REDDIT_SLOW=1
run() { echo "== $1 $2 $(date)"; node reddit_fetch.js "$@"; rc=$?; echo "exit $rc $(date)"; [ $rc -ne 0 ] && { echo "LANE_STOPPED rc=$rc"; exit $rc; }; sleep $((30 + RANDOM % 60)); }
G="apartment recommendations|best apartments|where to live|off campus housing|apartments to avoid|worst apartment|worst landlord|housing advice|cheap apartment|quiet apartment|grad student apartment|which apartment|apartment review|student housing|condo"
sleep ${2:-0}
case $1 in
florida)
  run ../data/florida/cache/reddit_corpus.json ufl "$G|midtown apartment|sorority row apartment|Archer Road apartment|SW 20th Ave apartment|Butler Plaza apartment|downtown Gainesville apartment" 120
  run ../data/florida/cache/reddit_corpus.json GNV "UF student apartment|apartment recommendations|apartments to avoid" 30
  ;;
uiuc)
  run ../data/uiuc/cache/reddit_corpus.json UIUC "$G|private certified housing|Green Street apartment|Urbana apartment|JSM|Green Street Realty|Campustown apartment|co-op" 120
  ;;
minnesota)
  run ../data/minnesota/cache/reddit_corpus.json uofmn "$G|Dinkytown apartment|Stadium Village apartment|Como apartment|Prospect Park apartment|Marcy Holmes apartment|West Bank apartment|co-op" 120
  ;;
purdue)
  run ../data/purdue/cache/reddit_corpus.json Purdue "$G|Chauncey apartment|West Lafayette apartment|Lafayette apartment|Discovery Park apartment|Granite|co-op" 120
  ;;
fiu)
  run ../data/fiu/cache/reddit_corpus.json FIU "$G|Sweetwater apartment|apartments near FIU|Doral apartment|Fontainebleau apartment|Westchester apartment" 120
  run ../data/fiu/cache/reddit_corpus.json Miami "FIU apartment|apartments near FIU|FIU student housing" 30
  ;;
*) echo "unknown campus"; exit 2;;
esac
echo "LANE_DONE $1 $(date)"
