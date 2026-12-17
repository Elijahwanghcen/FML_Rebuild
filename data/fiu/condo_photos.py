"""MLS listing photos for FIU condos (use approved by Elijah 2026-12-16) -> out/photos.json, only for a condo with an empty gallery. Every photo was looked at
by eye; the MLS watermark is left as it is. Safe to run twice; run after anything that rewrites photos.json.   python3 condo_photos.py"""
import json,io,urllib.request,concurrent.futures as cf
from pathlib import Path
from PIL import Image
H=Path(__file__).resolve().parent; P=H/'condo_photo_candidates.json'; O=H/'out/photos.json'
c=json.load(open(P)); out=json.load(open(O)); B={b['canonical_name']:b for b in json.load(open(H/'out/buildings.json'))}
def size(n):
    v=c['photos'][n]
    if v.get('w'): return n,(v['w'],v['h']),None
    for t in range(2):
        try:
            r=urllib.request.urlopen(urllib.request.Request(v['image_url'],headers={'User-Agent':'Mozilla/5.0'}),timeout=30)
            return n,Image.open(io.BytesIO(r.read())).size,None
        except Exception as e: err=str(e)[:80]
    return n,None,err
with cf.ThreadPoolExecutor(4) as ex: R=list(ex.map(size,c['photos']))
bad=[];added=kept=0
for n,s,e in R:
    if not s: bad.append((n,e)); continue
    v=c['photos'][n]; v['w'],v['h']=s; b=B.get(n)
    if not b: bad.append((n,'not in buildings')); continue
    g=out.setdefault(b['objectID'],{'candidates':0,'cover':None,'gallery':[]})
    if g['gallery']: kept+=1; continue
    g.update(gallery=[{'src':v['image_url'],'title':f"{n} exterior",'source_page':v['source_page'],'w':s[0],'h':s[1]}],cover=v['image_url'],candidates=max(g.get('candidates') or 0,1),
        photo_source='mls_listing',photo_note='MLS listing photo (Miami MLS / SEFMLS watermark kept), use approved by Elijah 2026-12-16',checked_by_eye='2026-12-16',fewer_than_3='one MLS photo of the building')
    added+=1
c['_note']='MLS listing photos, one per condo, checked by eye. Elijah approved using them on 2026-12-16; condo_photos.py puts them in out/photos.json.'
json.dump(c,open(P,'w'),indent=1,ensure_ascii=False); json.dump(out,open(O,'w'),indent=1,ensure_ascii=False)
print('added',added,'already had own photos',kept,'failed',bad)
