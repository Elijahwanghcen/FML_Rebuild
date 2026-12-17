"""Contact sheets of every distinct layout image, for the eye check. -> scratch_img/plan_<n>.png + plan_index.json"""
import json,io,subprocess,collections,hashlib,os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw
from polite import dest
U=json.load(open('out/units_2026-12-15.json')); D=collections.OrderedDict()
for u in sorted(U,key=lambda u:u['property_objectID']):
    if u.get('layout_image_url'): D.setdefault(u['layout_image_url'],[]).append((u['property_objectID'],u['name'],u['beds']))
L=list(D); os.makedirs('scratch_img/c',exist_ok=True)
def g(u):
    f='scratch_img/c/'+hashlib.sha1(u.encode()).hexdigest()[:16]
    if not os.path.exists(f):
        if 'arpm.com' in u or '/www.apartmentstore.com' in u[:32]: f=str(dest(u))
        else: subprocess.run(['curl','-sL','-m','30','-A','Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','-o',f,u.replace(' ','%20')])
    try:
        im=Image.open(f); im=im.convert('RGBA'); w=Image.new('RGBA',im.size,'white'); w.alpha_composite(im); return w.convert('RGB')
    except Exception: return None
with ThreadPoolExecutor(4) as ex: I=list(ex.map(g,L))
W,H,N=178,170,70
for k in range(0,len(L),N):
    S=Image.new('RGB',(W*10,H*7),'white'); d=ImageDraw.Draw(S)
    for j,im in enumerate(I[k:k+N]):
        X,Y=(j%10)*W,(j//10)*H; o,n,b=D[L[k+j]][0]; d.text((X+2,Y),f"{k+j} {o[:24]}",fill='red'); d.text((X+2,Y+10),f"{b}b {n[:26]}"+('' if im else ' UNREADABLE'),fill='blue')
        if im: im.thumbnail((W-6,H-26)); S.paste(im,(X,Y+23))
    S.save(f'scratch_img/plan_{k}.png')
json.dump([[a,D[a]] for a in L],open('scratch_img/plan_index.json','w'),indent=0)
print(len(L),'unreadable',[(D[a][0],a[:90]) for a,i in zip(L,I) if i is None][:20])
