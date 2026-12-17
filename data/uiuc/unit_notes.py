"""Every kept row says what its unit count rests on."""
import json,re
R=json.load(open('roster_final.json'))
for b in R:
    s=str(b.get('units_source') or ''); e=re.search(r'footprint estimate (\d+)',s)
    if b.get('units'): b['units_note']=f"{b['units']} units, {s}"
    elif e: b['units_note']=f"unit count unknown; about {e[1]} from building footprint x floors"+(' (building finished 2025-26, newer than the footprint data; manager page describes a multi-unit building)' if int(e[1])<5 else '')
    else: b['units_note']='unit count unknown: no count in the city layer or a usable footprint; named apartment complex with its own or its manager\'s page'
X={'Newman Hall':'unit count unknown: private certified dorm rented by the room (suites and traditional rooms)','Chapter':'unit count unknown: about 26 rooms and 65 beds in an old sale listing; rented by the room with meals','305 N Lincoln Ave':'60 units (broker sale report for Lincoln Place Apartments)','Town & Country Apartments':'unit count unknown; multi-building complex on its own site','808 W Springfield Ave':'unit count unknown; three-floor apartment building on the manager page','Campus Center':'unit count unknown: the city layer has the address with 0 units (mixed-use); the manager lists 1 to 3 bedroom plans','507 S Second St':'unit count unknown: the city layer has the address with 0 units; apartment building on the manager page','303 S Fifth St':'unit count unknown: the city layer has the address with 0 units; manager lists 1 to 4 bedrooms and a penthouse floor','209 E Armory Ave':'unit count unknown: the city layer has the address with 0 units; several flats on the manager list','2006-2008 Vawter St':'unit count unknown; three-storey buildings, unit numbers run to 310 on the manager portal'}
for b in R:
    if b['canonical_name'] in X: b['units_note']=X[b['canonical_name']]
from own_pins import BYBED,DORM
for b in R:
    n=b['canonical_name']
    if n in DORM: b['building_type'],b['type_reason']='dorm','privately run certified housing'
    elif n in BYBED: b['building_type'],b['type_reason']='student_housing',BYBED[n]
    elif b['building_type']!='apartment': b['type_reason']='was '+b['building_type']+'; a manager leases whole units here'; b['building_type']='apartment'
HOLDS={'411 E Healey St':'University Group by a Reddit post, but its site lists no such building now; only listing sites show it','903 N Lincoln Ave':'manager site 1lproperties.com is only a Coming Soon page'}
for b in R:
    if b['canonical_name'] in HOLDS: b['publish_hold']=HOLDS[b['canonical_name']]
for b in R:
    if b['canonical_name']=='305 N Lincoln Ave' and not b.get('units'): b['units'],b['units_source']=60,'broker sale report for Lincoln Place Apartments'
    b['publish_wave']=1 if (b.get('units') or 0)>=12 else 2   # 1 = known 12+ units, published first (Elijah 2026-12-15)
json.dump(R,open('roster_final.json','w'),indent=1,ensure_ascii=False); print('units_note on',len(R))
