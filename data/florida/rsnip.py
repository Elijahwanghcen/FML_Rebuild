import json,re,sys
C=json.load(open('cache/reddit_corpus.json'))
def snip(rx,k=5,w=110,need=None):
    o=[]
    for p in C:
        for t in [p.get('title') or '',p.get('body') or '']+list(p.get('comments') or []):
            t=t if isinstance(t,str) else str(t.get('body') if isinstance(t,dict) else t)
            for m in re.finditer(rx,t,re.I):
                s=re.sub(r'\s+',' ',t[max(0,m.start()-w):m.end()+w])
                if need and not re.search(need,s,re.I): continue
                o.append((str(p.get('created') or p.get('date') or '')[:10],s)); break
    return o
if __name__=='__main__':
    for rx,need in [(r'\bnook\b',None),(r'crossing at santa|the crossings?\b',None),(r'\bcentric\b',None),(r'\bthe niche\b|\bblvd\b',r'niche|rename|former|called|now|37'),(r'formerly|used to be (called )?|renamed|rebrand\w*|changed (its|their) name|old name|previously (called|known)|now called|now known',None)]:
        r=snip(rx,need=need); print('##',rx[:40],len(r)); [print('  ',d,s[:270]) for d,s in r[:26 if rx.startswith('formerly') else 8]]
