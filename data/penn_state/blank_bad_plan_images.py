"""Photos the readers took for floor plans (eye-checked 2026-12-15): blank them in the latest units file. Run after every refresh, before write_listings.py."""
import json,glob
B=set(json.load(open('cache/bad_plan_images.json'))); f=sorted(glob.glob('out/units_20*.json'))[-1]; U=json.load(open(f)); n=0
for u in U:
    if u.get('layout_image_url') in B: u['layout_image_url']=''; n+=1
json.dump(U,open(f,'w'),indent=1); print('blanked',n)
