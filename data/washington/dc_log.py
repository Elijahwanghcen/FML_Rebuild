"""running log of double-check searches: dc_searches.json {street_key or name: {"searches":[...], "notes": ...}}. usage: dc_log.py <<< 'name | query | note' lines"""
import json,sys,pathlib
f=pathlib.Path(__file__).parent/"dc_searches.json"; d=json.loads(f.read_text()) if f.exists() else {}
for l in sys.stdin:
    p=[x.strip() for x in l.rstrip("\n").split("|")]
    if len(p)<2: continue
    e=d.setdefault(p[0],{"searches":[],"notes":[]})
    if p[1] and p[1] not in e["searches"]: e["searches"].append(p[1])
    if len(p)>2 and p[2]: e["notes"].append(p[2])
f.write_text(json.dumps(d,indent=1,ensure_ascii=False)); print(len(d))
