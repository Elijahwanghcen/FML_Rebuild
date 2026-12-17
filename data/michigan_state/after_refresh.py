"""Run after every refresh, before write_listings.py. Blanks photos the readers took for floor plans (eye check 2026-12-16, list in
bad_plan_images.json) and sets baths to the number in the source's own plan name when the two differ."""
import json, glob, re
B = set(json.load(open("bad_plan_images.json"))); f = sorted(glob.glob("out/units_20*.json"))[-1]; U = json.load(open(f)); n = 0; c = []
for u in U:
    if u.get("layout_image_url") in B: u["layout_image_url"] = None; n += 1
    m = re.search(r"\b(\d(?:\.5)?)\s*(?:Bath|Ba\b)", u["name"] or "", re.I)
    if m and u.get("baths") is not None and float(m[1]) != float(u["baths"]): c.append((u["property_objectID"], u["name"], u["baths"])); u["baths"] = float(m[1]) if "." in m[1] else int(m[1])
json.dump(U, open(f, "w"), indent=1); print(f, "blanked", n, "| baths set from name", len(c), c[:15])
