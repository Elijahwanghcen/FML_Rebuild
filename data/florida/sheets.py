"""Contact sheets: python3 sheets.py photos|plans -> sheets/<kind>/NN.jpg + index.json (row/col -> building, src)."""
import json,sys,hashlib,urllib.request,urllib.parse,pathlib,io
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw,ImageFont
import unpriced as X
kind=sys.argv[1]; D=pathlib.Path('sheets')/kind; D.mkdir(parents=True,exist_ok=True); T=pathlib.Path('cache/thumbs'); T.mkdir(parents=True,exist_ok=True)
F=ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc',15); F2=ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc',19)
W,H,PER,ROWS=(285,200,5,6) if kind.startswith('photos') else (190,170,8,8) if kind=='plans2' else (285,230,5,6)
def get(u):
    p=T/(hashlib.sha1(u.encode()).hexdigest()[:20]+'.jpg')
    if not p.exists():
        try:
            b=urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(u,safe="%/:=&?~#+!$,;'@()*[]"),headers={'User-Agent':'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/158.0.0.0 Safari/537.36'}),timeout=40).read()
            if b.lstrip()[:5] in(b'<svg ',b'<?xml') or b'<svg' in b[:600]:
                import subprocess,tempfile; t=pathlib.Path(tempfile.mkdtemp())/'a.svg'; t.write_bytes(b); subprocess.run(['qlmanage','-t','-s','700','-o',str(t.parent),str(t)],capture_output=True,timeout=40); b=(t.parent/'a.svg.png').read_bytes()
            im=Image.open(io.BytesIO(b)); im=im.convert('RGBA'); bg=Image.new('RGB',im.size,'white'); bg.paste(im,mask=im.split()[3]); bg.thumbnail((W-6,H-30)); bg.save(p,quality=80)
        except Exception: return None
    return p
rows=[]
if kind=='plans2':
    for a,n,g in json.load(open('plans2.json')):
        for i in range(0,min(len(g),40),8): rows.append((a,n,g[i:i+8]))
elif kind=='photos2':
    C=json.load(open('photos_cand.json'))
    for b in X.R:
        s=X.slugify(b['canonical_name']); g=C.get(s) or []
        for i in range(0,len(g),5): rows.append((s,b['canonical_name']+(' (2)' if i else ''),[(x['src'],(x.get('title') or x['src'].split('?')[0].rsplit('/',1)[-1])) for x in g[i:i+5]]))
elif kind=='photos':
    P=json.load(open('out/photos.json'))
    for b in X.R:
        s=X.slugify(b['canonical_name']); g=(P.get(s) or {}).get('gallery') or []
        if g: rows.append((s,b['canonical_name'],[(x['src'],x.get('title') or '') for x in g[:5]]))
else:
    for b in X.R:
        s=X.slugify(b['canonical_name']); seen=[]
        for x in X.by[s]:
            u=x.get('layout_image_url')
            if u and u not in [a for a,_ in seen]: seen.append((u,f"{x['beds']}bd {str(x['name'])[:26]}"))
        for i in range(0,min(len(seen),15),5): rows.append((s,b['canonical_name']+(f' ({i//5+1})' if i else ''),seen[i:i+5]))
with ThreadPoolExecutor(8) as ex: list(ex.map(get,{u for r in rows for u,_ in r[2]}))
idx={}
for n in range(0,len(rows),ROWS):
    im=Image.new('RGB',(W*PER,(H+24)*ROWS),'white'); d=ImageDraw.Draw(im); k=f'{n//ROWS:02d}'
    for r,(s,nm,g) in enumerate(rows[n:n+ROWS]):
        y=r*(H+24); d.rectangle([0,y,W*PER,y+23],fill=(30,60,110)); d.text((6,y+1),f'ROW {r+1}: {nm}',fill='white',font=F2)
        for c,(u,t) in enumerate(g):
            p=get(u); idx[f'{k}/{r+1}/{c+1}']={'slug':s,'src':u,'title':t}
            if p: im.paste(Image.open(p),(c*W+3,y+26))
            else: d.text((c*W+8,y+60),'(no image)',fill='red',font=F)
            d.text((c*W+4,y+H+4),f'{c+1}: {t[:34]}',fill='black',font=F)
    im.save(D/f'{k}.jpg',quality=80)
json.dump(idx,open(D/'index.json','w'),indent=0); print(kind,len(rows),'rows',(len(rows)+ROWS-1)//ROWS,'sheets',len(idx),'images')
