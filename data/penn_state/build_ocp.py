"""Named communities from the university's off-campus directory (cache/ocp_rows.json) -> cand_ocp.json. Lead list only: name + address + pin."""
import json,re
from pathlib import Path
D=Path(__file__).resolve().parent; out={}
for n,a,c,lat,lng,pb,sub,sh,*_ in json.load(open(D/'cache/ocp_rows.json')):
    n=(n or '').strip()
    if sub or sh or not a or not lat or 'state college' not in (c or '').lower() or re.match(r'^\d',n): continue
    if re.search(r"subl|lease|bed(room)?s?\b|private|spring|summer|fall\b|studio|house\b|home\b|room|\$|takeover|available|student|duplex|walk|minute|space at|apartment$|paradise",n,re.I): continue
    out.setdefault(n.lower(),{"name":n,"address":f"{a}, State College, PA","lat":lat,"lng":lng,"type":"Apartment","sources":["campus_directory"]})
(D/'cand_ocp.json').write_text(json.dumps(list(out.values()),indent=1)); print(len(out))
