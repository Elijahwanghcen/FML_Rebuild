"""City-layer buildings (5+ units) with no manager lead: are they named in any saved manager text (replica buildings, '601-603 E Clark')?"""
import json,re,html,glob
H=['310 E Chalmers','503 E Clark','311 E White','110 E John','106 E John','108 E John','57 E Healey','807 S First','809 S First','907 S Third']
G=json.load(open('cache/gis_missing.json'))
T=[]
for p in json.load(open('cache/mgr/ug_getallproperties.json'))['properties']: T.append((p['seo_url'],re.sub(r'\s+',' ',re.sub('<[^>]+>',' ',html.unescape(p['page_heading']+' '+(p['full_description'] or '')+' '+' '.join(d['unit_comments'] or '' for d in p['property_details']))))))
for f in glob.glob('raw/*/*.html')+glob.glob('cache/mgr/*.html')+glob.glob('cache/peek/*'):
    try: T.append((f,re.sub(r'\s+',' ',re.sub('<[^>]+>',' ',open(f,errors='replace').read()))))
    except IsADirectoryError: pass
O={'First':'(?:First|1st)','Second':'(?:Second|2nd)','Third':'(?:Third|3rd)','Fourth':'(?:Fourth|4th)','Fifth':'(?:Fifth|5th)','Sixth':'(?:Sixth|6th)'}
def rx(a):
    m=re.match(r'(\d+)(?:-\d+)? ([NSEW]) (\w+)',a)
    if not m: return None
    n,d,s=m.groups(); return re.compile(rf'(?:\b{n}\b[\s/&,\d-]{{0,12}}|\b\d{{2,4}}-{n} ?){d}\.? {O.get(s,s)}\b',re.I)
for u,a in [(0,h) for h in H]+[(g[0],g[2]) for g in G]:
    r=rx(a)
    if not r: continue
    hit={}
    for n,t in T:
        m=r.search(t)
        if m: hit[n]=t[max(0,m.start()-50):m.end()+40]
    if hit and len(hit)<14: print(u,a,'|',[(k[-46:],v) for k,v in list(hit.items())[:2]])
