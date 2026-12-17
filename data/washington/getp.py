"""getp.py url[|r] ... : one plain load (|r = shared browser), prints text with prices first"""
import sys,re,hashlib,os; sys.path.insert(0,'../../aggregator')
import listing_adapters as LA; from webtext import to_text
n=int(sys.argv[1])
for a in sys.argv[2:]:
    u,_,r=a.partition('|'); f='cache/getp_'+hashlib.sha1(a.encode()).hexdigest()[:10]+'.html'
    try: h=open(f).read() if os.path.exists(f) else (LA._rendered(u) if r else LA.HX.fetch(u))
    except Exception as e: print('ERR',u,str(e)[:100]); continue
    h=h or ''; open(f,'w').write(h) if h else None
    t=' '.join(to_text(h,u,keep_links=False,limit=90000).split()); m=re.search(r'\$\s?\d{3}|\$\d,\d{3}',t); i=max(0,(m.start() if m else 0)-300); print('##',u,f,len(h),len(t),'$' if m else 'no$','|',t[i:i+n]); print()
