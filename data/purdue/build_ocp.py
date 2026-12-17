"""Named communities from the university's off-campus directory (cache/ocp_rows.json) -> cand_ocp.json. Lead list only: name + address + pin."""
import json,re
from pathlib import Path
D=Path(__file__).resolve().parent; out={}
for r in json.load(open(D/'cache/ocp_rows.json')):
    n=r['name'].strip(); g=r['g']
    if re.match(r'^\d',n) or not g.get('lat') or not g.get('a') or 'afayette' not in (g.get('c') or '').lower().replace('layf','laf'): continue
    if re.search(r"subl|lease|bed(room)?s?\b|private|spring|summer|fall\b|studio|house\b|home\b|room|\$|takeover|\d[xX]\d|\bBR\b|fraternity|close to|walk|campus!|garages|duplex|bungalow|neighborhood|minutes|units? |utilities|living!|apt\b|condo|boutique|^granite$|^weida apart|^muinzer|^evergreen|^sorola|^student|^apartment|^less than",n,re.I): continue
    out.setdefault((n.lower(),g['a'].lower()),{"name":n,"address":f"{g['a']}, {g['c']}, {g['s']} {g.get('z') or ''}".strip(),"lat":g['lat'],"lng":g['lng'],"type":"Apartment","sources":["campus_directory"]})
(D/'cand_ocp.json').write_text(json.dumps(list(out.values()),indent=1)); print(len(out)); print([v['name'] for v in out.values()])
