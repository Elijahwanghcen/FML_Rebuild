import sys,re,glob; sys.path.insert(0,'../../aggregator')
from webtext import to_text
for s in sys.argv[2].split(','):
    for f in sorted(glob.glob(f'raw/{s}/floorplans*.html'))[:1] or sorted(glob.glob(f'raw/{s}/home.html')):
        t=' '.join(to_text(open(f,errors='replace').read(),'http://x/',keep_links=False,limit=60000).split()); m=re.search(r'\$\s?\d',t); i=max(0,(m.start() if m else 0)-200); print('##',s,f.split('/')[-1],len(t),'$' if m else 'no$','|',t[i:i+int(sys.argv[1])]); print()
