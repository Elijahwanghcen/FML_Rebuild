#!/bin/zsh
cd ~/FML_rebuild/data/uiuc/cache
for t in place address building; do
 [ -s ov_union_$t.geojsonseq ] || overturemaps download --no-stac --bbox=-88.335,40.030,-88.150,40.165 -f geojsonseq -t $t -o ov_union_$t.geojsonseq
done
ls -la ov_union*
