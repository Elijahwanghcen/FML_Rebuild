"""Remove buildings that left the roster (merged into another) from the outputs the build does not rewrite."""
import json, sys
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1] / "aggregator")); from enrich_site import slugify
live = {slugify(b["canonical_name"]) for b in json.loads((D / "roster_enrich.json").read_text())}
for f in [*sorted((D / "out").glob("units*.json")), D / "out/photos.json", D / "private/places_enrich.json"]:
    d = json.loads(f.read_text()); n = len(d)
    d = {k: v for k, v in d.items() if k in live} if isinstance(d, dict) else [u for u in d if u["property_objectID"] in live]
    if len(d) != n: f.write_text(json.dumps(d, indent=1, ensure_ascii=False)); print(f.name, n, "->", len(d))
