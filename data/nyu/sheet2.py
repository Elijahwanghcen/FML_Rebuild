"""sheet.py out.jpg  (stdin: one 'label<TAB>url' per line): contact sheet for the eye checks"""
import sys,io,urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw
L=[l.rstrip('\n').split('\t') for l in sys.stdin if l.strip()]; W,H,N=int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4])
def g(x):
    try: return Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(x[1].replace(' ','%20'),headers={'User-Agent':'Mozilla/5.0'}),timeout=25).read())).convert('RGB')
    except Exception as e: return str(e)[:30]
with ThreadPoolExecutor(8) as p: I=list(p.map(g,L))
S=Image.new('RGB',(W*N,(H+14)*((len(L)+N-1)//N)),'white'); d=ImageDraw.Draw(S)
for i,(x,m) in enumerate(zip(L,I)):
    a,b=i%N*W,i//N*(H+14); d.text((a+2,b+1),x[0][:38],fill='black')
    if isinstance(m,str): d.text((a+4,b+60),m,fill='red')
    else: m.thumbnail((W-4,H-2)); S.paste(m,(a,b+13))
S.save(sys.argv[1],quality=80); print(len(L),S.size)
