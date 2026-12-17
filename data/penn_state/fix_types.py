"""building_type student_housing for communities leased by the bed (page says so or prices prove it, see merge_pins.BED and own_pins notes)."""
import json,sys; sys.path.insert(0,'../../aggregator'); from enrich_site import slugify
S=set('''the-maxxen meridian-on-college-avenue parkway-plaza rise-at-state-college calder-commons the-heights-at-state-college the-bryn yugo-echelon-state-college haus-state-college tremont-student-living the-valley the-view
state-college-collective-on-northbrook blue-course-commons the-pointe-state-college the-yards-at-old-state the-station-state-college yugo-pinnacle-state-college the-legacy-at-state-college the-retreat-on-westerly oliv-hetzel oliv-highland
brexx-at-state-college co-space alight-state-college aspen-state-college state-college-collective-aaron-i state-college-collective-aaron-ii the-villas-at-happy-valley state-college-collective-on-oakwood state-college-collective-on-farmstead'''.split())
for f in('roster_final.json','roster_enrich.json'):
    R=json.load(open(f)); n=0
    for b in R:
        if slugify(b['canonical_name']) in S: b['building_type']='student_housing'; n+=1
    json.dump(R,open(f,'w'),indent=1,ensure_ascii=False)
print('student_housing',n,'of',len(S))
