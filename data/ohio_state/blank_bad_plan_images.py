"""OSU-local post-filter (2026-12-14): clear layout_image_url on rows whose plan image was eye-checked as NOT a floor plan
(plan_image_review_E.json: exterior/interior photos, placeholders, dead links). The shared plan_image_overrides.json can
only FILL a missing image, not clear a bad one, and refresh attaches images with fetch=False (no image_gate check).
Run after every refresh_listings until shared code can drop images:  python3 data/ohio_state/blank_bad_plan_images.py"""
import json, glob
from pathlib import Path
D = Path(__file__).resolve().parent
bad = {(b["property_objectID"], b["url"]) for b in json.load(open(D / "plan_image_review_E.json"))["bad"]}
for f in sorted(glob.glob(str(D / "out" / "units_*.json"))) + [str(D / "out" / "units.json")]:
    rows = json.load(open(f)); n = 0
    for r in rows if isinstance(rows, list) else []:
        if (r.get("property_objectID"), r.get("layout_image_url")) in bad:
            r["layout_image_url"] = ""; r["layout_image_cleared"] = "not a floor plan (eye-check 2026-12-14)"; n += 1
    if n:
        Path(f).write_text(json.dumps(rows, indent=1))
    print(Path(f).name, "cleared", n)
