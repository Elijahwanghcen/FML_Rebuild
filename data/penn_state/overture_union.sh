#!/bin/zsh
cd ~/FML_rebuild/data/penn_state/cache
for t in place building address; do for i in 1 2 3 4 5; do
 [ -s ov_union_$t.geojsonseq ] && break; overturemaps download --no-stac --bbox=-77.935,40.748,-77.800,40.850 -f geojsonseq -t $t -o ov_union_$t.geojsonseq || { rm -f ov_union_$t.geojsonseq; sleep 15; }
done; done; ls -la ov_union*
