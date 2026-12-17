#!/bin/zsh
# Second set. One tab per campus, total speed set by ~/.fml_reddit_gate.json. usage: lanes_2026-12-15b.sh <slug> <start delay s>
cd ~/FML_rebuild/aggregator
export NODE_PATH=$(npm root -g) FML_REDDIT_SLOW=1
run() { echo "== $1 $2 $(date)"; node reddit_fetch.js "$@"; rc=$?; echo "exit $rc $(date)"; [ $rc -ne 0 ] && { echo "LANE_STOPPED rc=$rc"; exit $rc; }; sleep $((30 + RANDOM % 60)); }
G="apartment recommendations|best apartments|where to live|off campus housing|apartments to avoid|worst apartment|worst landlord|housing advice|cheap apartment|quiet apartment|grad student apartment|which apartment|apartment review|student housing|condo"
sleep ${2:-0}
D=../data/$1/cache; mkdir -p $D; C=$D/reddit_corpus.json
case $1 in
washington)
  run $C udub "$G|U District apartment|University District apartment|Wallingford apartment|Roosevelt apartment|Ravenna apartment|The Ave apartment|U Village apartment|Capitol Hill apartment|co-op" 120
  run $C Seattle "UW student apartment|U District apartment|University District apartment" 30 ;;
nyu)
  run $C nyu "$G|East Village apartment|StuyTown|Greenwich Village apartment|Downtown Brooklyn apartment|Jersey City apartment|doorman building|broker|guarantor apartment|commuting apartment" 120 ;;
penn_state)
  run $C PennStateUniversity "$G|downtown State College apartment|Beaver Ave apartment|College Ave apartment|Toftrees apartment|Vairo apartment|townhouse|realty|co-op" 120 ;;
michigan_state)
  run $C msu "$G|East Lansing apartment|Grand River apartment|Cedar Village|Chandler Crossings|Okemos apartment|Lansing apartment|townhouse|co-op" 120
  run $C lansing "MSU student apartment|East Lansing apartment|apartments to avoid" 30 ;;
*) echo "unknown campus"; exit 2;;
esac
echo "LANE_DONE $1 $(date)"
