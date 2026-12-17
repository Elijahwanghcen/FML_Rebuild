import json,re,sys
C=json.load(open('cache/reddit_corpus.json'))
def T(t): return '\n'.join([t.get('title') or '',t.get('body') or '']+[ (c if isinstance(c,str) else c.get('body') or '') for c in (t.get('comments') or [])])
def ctx(rx,w=110,n=4,subs=None):
    out=[]
    for t in C:
        s=T(t)
        for m in list(re.finditer(rx,s))[:2]: out.append((t['sub'],t['id'],t.get('date') or t.get('created') or '',' '.join(s[max(0,m.start()-w):m.end()+w].split())))
    ids={o[1] for o in out}; return len(ids),out[:n]
if __name__=='__main__':
    for rx in sys.argv[1:]:
        k,o=ctx(rx); print('##',rx,k); [print('  ',x[0],x[1],x[2],x[3][:270]) for x in o]
