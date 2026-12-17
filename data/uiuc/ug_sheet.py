import json,io,subprocess
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw
R={b['website'].rsplit('/',1)[1] for b in json.load(open('roster_final.json')) if 'ugroupcu' in (b['website'] or '')}
U=json.load(open('cache/mgr/ug_getallproperties.json'))['properties']
L=list(dict.fromkeys(d['floor_plan'] for p in U if p['seo_url'] in R or 1 for d in p['property_details'] if d['floor_plan']))
def g(f):
    d=subprocess.run(['curl','-sL','-m','30','-A','Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','https://admin.ugroupcu.com/property_images/floor_plan/'+f.replace(' ','%20')],capture_output=True).stdout
    try: return Image.open(io.BytesIO(d)).convert('RGB')
    except Exception: return None
with ThreadPoolExecutor(4) as ex: I=list(ex.map(g,L))
W=120
for k in range(0,len(L),130):
    S=Image.new('RGB',(W*13,(W+10)*10),'white'); D=ImageDraw.Draw(S)
    for j,im in enumerate(I[k:k+130]):
        if im is None: D.text(((j%13)*W,(j//13)*(W+10)),f'{k+j} X',fill='red'); continue
        im.thumbnail((W-4,W-4)); X,Y=(j%13)*W,(j//13)*(W+10); S.paste(im,(X,Y+10)); D.text((X+2,Y),str(k+j),fill='red')
    S.save(f'scratch_img/ug_{k}.png')
json.dump(L,open('scratch_img/ug_index.json','w')); print(len(L),sum(i is None for i in I))
