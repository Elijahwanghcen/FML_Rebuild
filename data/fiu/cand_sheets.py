"""All photo candidates for buildings whose automatic pick needs a better set -> photo_check/cand_<id>.jpg + cand.json"""
import sys,json,io,hashlib,concurrent.futures as cf
from pathlib import Path
D=Path(__file__).parent; sys.path.insert(0,str(D.parent.parent/'aggregator'))
import building_photos as BP
from photo_sheets import thumb
from PIL import Image,ImageDraw,ImageFont
B={b['objectID']:b for b in json.load(open(D/'out/buildings.json'))}; F=ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc",16); out={}
for k in sys.argv[1:]:
    rd=D/'raw'/k; meta=json.loads((rd/'meta.json').read_text()); c=BP.candidates(rd,meta,B[k]['website_url'])
    u=[]; [u.append(x['src'] if isinstance(x,dict) else (x[0] if isinstance(x,(tuple,list)) else x)) for x in c]; u=list(dict.fromkeys(u))[:36]; out[k]=u
    with cf.ThreadPoolExecutor(8) as ex: T=list(ex.map(thumb,u))
    im=Image.new('RGB',(6*255,20+172*((len(u)+5)//6)),'white'); d=ImageDraw.Draw(im); d.text((3,1),k,fill='black',font=F)
    for i,t in enumerate(T):
        x,y=255*(i%6),20+172*(i//6)
        if t: j=Image.open(t); j.thumbnail((250,168)); im.paste(j,(x,y))
        d.rectangle([x,y,x+24,y+18],fill='yellow'); d.text((x+2,y+1),str(i),fill='black',font=F)
    im.save(D/'photo_check'/f'cand_{k}.jpg',quality=78); print(k,len(u),sum(t is None for t in T))
json.dump(out,open(D/'photo_check/cand.json','w'),indent=1)
