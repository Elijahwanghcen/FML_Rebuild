"""Types and pin-name aliases after apply_resolutions/include_pinned. python3 fix_rows.py roster_final.json roster_enrich.json"""
import json,sys,re,math
sys.path.insert(0,'/Users/elijahwangchen/FML_rebuild/aggregator')
from pathlib import Path
_H=Path(__file__).resolve().parent
PARC=json.load(open(_H/'cache/parcels.json')) if (_H/'cache/parcels.json').exists() else []
OLD={b['objectID'] for b in json.load(open(_H/'private/before_wide_2026-12-16/out/buildings.json'))} if (_H/'private/before_wide_2026-12-16/out/buildings.json').exists() else set()
def _hv(a,b,c,d):
    r=6371000;p1,p2=math.radians(a),math.radians(c);x=math.sin((p2-p1)/2)**2+math.cos(p1)*math.cos(p2)*math.sin(math.radians(d-b)/2)**2
    return 2*r*math.asin(math.sqrt(x))
def parcel_units(b):
    """Whole-community unit count from the county parcel layer (>=5-unit non-condo rows): the parcel at the building's address number, plus other parcels of the same owner within 350 m. None when no parcel matches (a footprint estimate counted one building)."""
    near=[q for q in PARC if _hv(b.get('pin_lat',b.get('lat')),b.get('pin_lng',b.get('lng')),q['lat'],q['lng'])<=350]
    num=re.match(r'\s*(\d+)',b.get('address') or '')
    base=[q for q in near if num and re.match(r'\s*'+num.group(1)+r'\b',q['TRUE_SITE_ADDR'] or '')] or []
    if not base: return None
    own={q['TRUE_OWNER1'] for q in base}
    return sum(q['UNIT_COUNT'] for q in near if q['TRUE_OWNER1'] in own)
BAD={'Robert house','Milton Apartment','Condomio Milton','Doral View Fontainebleau','Advenir At University Park','Beekman First Holdings LLC (260)'}
STU={'Lapis','The One at University City','109 Tower','Terrazul','4th Street Commons','Identity Miami','Sweetwater House'}
for f in sys.argv[1:]:
    R=json.load(open(f))
    for b in R:
        b['aliases']=[a for a in b.get('aliases',[]) if a not in BAD]
        if b.get('entity_type')=='condo_community':
            b['building_type']='condo'; continue
        pu=parcel_units(b)
        from enrich_site import slugify as _sl
        if pu: b['units_est']=pu
        elif _sl(b['canonical_name']) not in OLD: b['units_est']=None
        b['building_type']='student_housing' if b['canonical_name'] in STU else 'apartment'
        # select_roster matches any name that contains 'vista' or 'west'; no thread names these three (Vista = Advenir)
        if b['canonical_name'] in ('Vista Del Lago IV','Green Briar West Apartments','7 West') and b.get('reddit_threads'):
            b['student_score']=round(b['student_score']-min(3,b['reddit_threads']),1); b['reddit_threads']=0
            b['tier']='A' if b['student_score']>=4 else 'B' if b['student_score']>=2 else 'C'
    json.dump(R,open(f,'w'),indent=1)
