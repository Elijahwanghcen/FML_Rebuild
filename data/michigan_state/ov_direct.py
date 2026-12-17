"""Overture from its public S3 dataset with the package's own reader (stac=False = documented --no-stac mode). The CLI still asks the
STAC catalog for the release list, which was rate limited (429) on 2026-12-15."""
import sys
from overturemaps.core import record_batch_reader
from overturemaps.cli import get_writer, copy
t=sys.argv[1]; out=f"cache/ov_union_{t}.geojsonseq"
r=record_batch_reader(t,(-84.575,42.665,-84.385,42.800),"2026-11-18.0",None,None,False)
with get_writer("geojsonseq",out,schema=r.schema) as w: copy(r,w)
print(t,"done")
