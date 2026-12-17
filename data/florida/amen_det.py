"""Amenities from saved pages without the LLM: list items (enrich_amenities pass A) plus comma / bullet / line segments of the
page text looked up in the same hand-vetted alias map. Fills buildings with no amenities.json and adds to those under 5 terms.
Marked llm_skipped so the LLM pass at the end knows which ones it has not read."""
import sys,json,re,glob,os; sys.path.insert(0,'../../aggregator')
import enrich_amenities as E
from common import campus
from pathlib import Path
cfg=campus('florida'); done=[]
NAV=re.compile(r'nearby|near by|minutes? (from|to)|walk to|close to|\bno\b|not (allowed|available|included)',re.I)
for mf in glob.glob('raw/*/meta.json'):
    rd=Path(mf).parent; m=json.load(open(mf)); ap=rd/'amenities.json'
    if not any(p.stat().st_size>20000 for p in rd.glob('*.html')): continue
    old=json.loads(ap.read_text()) if ap.exists() else None
    if old and old['n']>=5: continue
    f=dict(old['amenities']) if old else {}
    for kind,url in m['pages'].items():
        if re.search('swamprent|gatorrent',url or ''): continue   # their pages carry the whole search-filter list
        p=rd/f'{kind}.html'
        if not p.exists(): continue
        h=p.read_text(errors='replace'); t=E.to_text(h,url,keep_links=False,limit=18000)
        seg=[(s,'alias_map') for s in E.list_items(h)]+[(re.sub(r'^\W+|^(and|with|a|an|the)\s+','',s.strip(),flags=re.I),'alias_map_segment') for s in re.split(r'[,;•|\n]|\.\s| - | – ',t)]
        for s,me in seg:
            if not 3<=len(s)<=90 or NAV.search(s): continue
            for term in E.ALIAS.get(E.norm_string(s),[]):
                if term in E.TERMS and term not in f: f[term]={'status':E.qualifier(s),'evidence':s,'evidence_type':'stated','source_url':url,'method':me}
    r={'slug':rd.name,'amenities':f,'features':{L:sorted(t for t in f if E.LAYER.get(t)==L) for L in('apartment','community','premium')},'n':len(f),'pages_read':list(m['pages'])}
    if not old or old.get('llm_skipped'): r['llm_skipped']=True
    ap.write_text(json.dumps(r,indent=1)); done.append((rd.name,len(f)))
done.sort(key=lambda x:x[1]); print(len(done),'read; under 5:',[x for x in done if x[1]<5])
