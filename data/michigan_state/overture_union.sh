#!/bin/zsh
# one download per type for the whole area, then every area's cache file points at it (no repeated downloads)
cd ~/FML_rebuild/data/michigan_state/cache
for t in place address building; do
 [ -s ov_union_$t.geojsonseq ] || (cd .. && python3 ov_direct.py $t)
done
python3 - <<'P'
import json; from pathlib import Path
c=Path('.'); cfg=json.load(open('../../../campuses/michigan_state.json'))
for t in ["core"]+[x["name"].lower().replace(" ","_") for x in cfg["neighborhoods"]]:
    for k in ("place","address","building"):
        p=c/f"overture_{k}_{t}.geojsonseq"
        p.write_text(open(f"ov_union_{k}.geojsonseq").read() if t=="core" else "\n")
P
wc -l ov_union*; cd ~/FML_rebuild/aggregator && python3 discover_overture.py michigan_state
