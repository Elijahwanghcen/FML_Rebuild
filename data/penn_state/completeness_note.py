"""Adds the address-level answer to completeness.md: directory ads by name/address/position, and county parcels with 5+ units that no roster row covers."""
import json,re,math
R=json.load(open('roster_final.json')); t=open('completeness.md').read().split('\n## By address')[0].rstrip()
n=lambda s:re.sub(r'[^a-z0-9]','',s.lower()); G=json.load(open('cache/gis_parcels.json')); M=json.load(open('cand_manual.json')); tax={x for m in M for x in m['tax']}
A={a for g in G if g['tax'] in tax for a in g['addr']}
miss=[]; c=dict(name=0,address=0,position=0)
for r in json.load(open('cache/ocp_rows.json')):
    if 'State College' not in str(r[2]): continue
    if any(len(n(x))>5 and n(x) in n(r[0]) for b in R for x in [b['canonical_name']]+b['aliases']): c['name']+=1; continue
    a=re.sub(r'\s+(APT|UNIT|#).*','',r[1].upper().replace('.','')); a=re.sub(r'\b(AVENUE)\b','AVE',a); a=re.sub(r'\bSTREET\b','ST',a); a=re.sub(r'\bLANE\b','LN',a); a=re.sub(r'\bDRIVE\b','DR',a)
    for w,x in(('WEST','W'),('EAST','E'),('SOUTH','S'),('NORTH','N')): a=re.sub(rf'\b{w}\b',x,a)
    if a in A: c['address']+=1; continue
    if any(math.hypot((b['lat']-r[3])*111,(b['lng']-r[4])*84)<.045 for b in R): c['position']+=1; continue
    miss.append((r[0][:80],r[1]))
U=json.load(open('cache/parcels_unmatched.json'))
KN={'1400 MARTIN ST':'income-restricted (Park Crest Terrace)','500 E MARYLYN AVE':'senior community','200 LIONS HILL RD':'senior community','301 ROLLING RIDGE DR':'senior','120 E BEAVER AVE':'senior and income-restricted (Addison Court)','1680 BRISTOL AVE':'income-restricted (Stonebridge)','899 SOUTHGATE DR':'income-restricted (Yorkshire Village)','460 WAUPELANI DR':'income-restricted (Waupelani Heights)','611 UNIVERSITY DR':'offices (a dental practice is in suite 112)','805 OLD BOALSBURG RD':'community land trust','422 KEMMERER RD':'temporary housing charity'}
known=lambda g:next((KN[a] for a,_ in g['addr'] if a in KN),None)
U.sort(key=lambda g:-g['units']); big=[g for g in U if g['units']>=8 and g['type'] in('CA','CC','R')]
t+=f"\n\n## By address (most directory entries are ad titles, so they were matched again)\n\n- directory ads in State College: {sum(c.values())+len(miss)}; matched by name {c['name']}, by address {c['address']}, by position (45 m) {c['position']}, not matched {len(miss)}\n- not matched (houses, duplexes, rooms, single condo units unless noted):\n"+''.join(f'  - {a} | {b}\n' for a,b in miss)
t+=f"\n## County parcels with 5 or more units, within 4.4 km, that no roster row covers: {len(U)}\n\nLeft out because no name, manager, website or rental source ties them to student renting, or for the reason given. Those with 8 or more units:\n\n"+''.join(f"- {g['units']} units, {g['addr'][0][0].title()}, {round(g['dist']/1000,1)} km: {known(g) or 'no source beyond the county record'}\n" for g in big)
open('completeness.md','w').write(t); print(c,len(miss),miss)
