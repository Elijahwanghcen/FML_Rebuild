"""Contact sheet of every distinct layout image not already eye-checked (University Group and Green Street were checked at the source)."""
import json,io,subprocess,collections
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw
U=json.load(open('out/units_2026-12-15.json')); D=collections.OrderedDict(); n=collections.Counter()
for u in U:
    i=u.get('layout_image_url'); n[bool(i)]+=1
    if i and u['adapter'] not in('ugroup_property_json','greenst_property_json') and 'ugroupcu' not in i and 'greenstrealty' not in i: D.setdefault(i,(u['property_objectID'],u['name']))
L=list(D)
def g(u):
    d=subprocess.run(['curl','-sL','-m','30','-A','Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36',u.replace(' ','%20')],capture_output=True).stdout
    try: return Image.open(io.BytesIO(d)).convert('RGB')
    except Exception: return None
with ThreadPoolExecutor(4) as ex: I=list(ex.map(g,L))
W=118
for k in range(0,len(L),130):
    S=Image.new('RGB',(W*13,(W+10)*10),'white'); d=ImageDraw.Draw(S)
    for j,im in enumerate(I[k:k+130]):
        X,Y=(j%13)*W,(j//13)*(W+10); d.text((X+2,Y),str(k+j)+('' if im else ' X'),fill='red')
        if im: im.thumbnail((W-4,W-4)); S.paste(im,(X,Y+10))
    S.save(f'scratch_img/plan_{k}.png')
json.dump([[a,*D[a]] for a in L],open('scratch_img/plan_index.json','w'),indent=0)
print('rows with/without layout image',dict(n),'distinct to check',len(L),'unreadable',[D[a] for a,i in zip(L,I) if i is None][:12]); print(collections.Counter(D[a][0] for a in L).most_common(60))
