#!/bin/bash
# after the 12-15 02:25-02:35 network drop: wait for the running crawl, re-crawl every building read in that window, then go on
cd ~/FML_rebuild/data/minnesota
while kill -0 $1 2>/dev/null; do sleep 5; done
echo "== outage re-crawl $(date +%T)"
python3 - <<'P'
import glob,json,os,time,re
a,b=time.mktime((2026,12,15,2,22,0,0,0,-1)),time.mktime((2026,12,15,2,36,0,0,0,-1)); n=0
for f in glob.glob('raw/*/meta.json'):
    t=os.path.getmtime(f); m=json.load(open(f))
    if (a<t<b and (m.get('seed') or '').startswith('http')) or m['status']=='blocked_or_empty': os.remove(f); n+=1
bad=0
for f in glob.glob('cache/site/_shared/*.html'):
    h=open(f,errors='replace').read()
    if a<os.path.getmtime(f)<b and (len(h)<1500 or re.search(r'ERR_(INTERNET|NETWORK|NAME|CONNECTION|TIMED)',h)): os.remove(f); bad+=1
print('metas cleared',n,'bad cache files',bad)
P
python3 -u run_site.py || exit 1
cd ~/FML_rebuild/aggregator
for s in enrich_amenities enrich_listings build_json; do echo "== $s $(date +%T)"; python3 -u $s.py minnesota roster_enrich.json || exit 1; done; echo "ENRICH DONE $(date +%T)"
