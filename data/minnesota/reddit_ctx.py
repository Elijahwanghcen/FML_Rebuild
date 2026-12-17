import json,re,sys
C=json.load(open('cache/reddit_corpus.json')); C=C if isinstance(C,list) else C.get('posts',C)
def seg():
    for p in C:
        for t in [p.get('title') or '', p.get('body') or '']+list(p.get('comments') or []): yield p,str(t)
S=list(seg())
def ctx(rx,n=4,w=110,fl=0):
    out=[];ids=set()
    for p,t in S:
        for m in re.finditer(rx,t,fl):
            ids.add(p['id'])
            if len(out)<n: out.append((p['id'],re.sub(r'\s+',' ',t[max(0,m.start()-w):m.end()+w])))
            break
    return len(ids),out
if __name__=='__main__':
    for rx in sys.argv[1:]: k,o=ctx(rx); print('##',rx,k); [print('   ',i,x) for i,x in o]
