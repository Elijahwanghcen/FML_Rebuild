"""Step 4 of the double check for buildings with no site: look for each one's address or name in every manager page and portal list already read (cache/pages, cache/af_*.html)."""
import re,glob,html,collections,json,os
P={'Fraser Centre Apartments':r'217 W(est|\.)? Beaver|fraser cent','The Towers':r'403 S(outh|\.)? Allen','333 S Allen St':r'333 S(outh|\.)? Allen','University Court':r'university court|(619|625) S(outh|\.)? Pugh','108 W Beaver Ave':r'108 W(est|\.)? Beaver|202 S(outh|\.)? Allen','318 W Nittany Ave':r'318 W(est|\.)? Nittany|nittany terrace','703-707 S Allen St':r'70[357] S(outh|\.)? Allen','950/1000 W Aaron Dr':r'(950|1000) W(est|\.)? Aaron','501 W College Ave':r'501 W(est|\.)? College','1006-1007 Golfview Ave':r'golfview','101 E Beaver Ave':r'10[13] E(ast|\.)? Beaver','131 W Park Ave':r'131 W(est|\.)? Park','529 W College Ave':r'529 W(est|\.)? College','725 S Atherton St':r'725 S(outh|\.)? Atherton','129 Locust Lane':r'129 Locust','Duckpond Apartments':r'duck ?pond|83[246] E(ast|\.)? College','203-225 W Hamilton Ave':r'(203|211|221|225|229) W(est|\.)? Hamilton','Manorway':r'manor ?way|(524|534|554|613) Easterly','720-728 W College Ave':r'7(20|24|26|28) W(est|\.)? College|keystone building','The Willows':r'the willows|17[2-5]\d Blue Course'}
def dom(f): return os.path.basename(os.path.dirname(f)) if '/pages/' in f else os.path.basename(f)
fs=glob.glob('cache/pages/*/*')+glob.glob('cache/af_*.html'); H=collections.defaultdict(set)
for f in fs:
    if not os.path.isfile(f): continue
    t=re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',html.unescape(open(f,errors='replace').read())))
    for k,p in P.items():
        for m in re.finditer(p,t,re.I): H[k].add(dom(f)+': '+t[max(0,m.start()-40):m.end()+50])
ds=sorted({dom(f) for f in fs}); json.dump(dict(pages=len(fs),sites=ds,hits={k:sorted(v) for k,v in H.items()}),open('cache/step4_portfolio.json','w'),indent=1)
print(len(fs),len(ds),' '.join(ds))
for k in P: print('##',k,len(H[k]),sorted({h[:130] for h in H[k]})[:4])
