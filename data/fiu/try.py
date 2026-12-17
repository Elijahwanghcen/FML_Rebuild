"""python3 try.py backend url '{"params"}' ... : run one adapter, show rows"""
import sys,json; sys.path.insert(0,'/Users/elijahwangchen/FML_rebuild/aggregator')
import listing_adapters as LA
def t(b,u,p={}):
    rows,st=LA._run({'backend':b,'url':u,'params':p}); pr=sum(1 for r in rows if any(str(r.get(k) or '').strip('$0. -') for k in('rent','price','rent_min','base_rent')))
    print('##',b,u[:80],json.dumps(p)[:100],'->',st,len(rows)); 
    for r in rows[:int(6)]: print('   ',{k:v for k,v in r.items() if v not in(None,'',[],{})} if len(str(r))<420 else str({k:v for k,v in r.items() if v not in(None,'',[],{})})[:420])
    return rows
if __name__=='__main__':
    a=sys.argv[1:]
    for i in range(0,len(a),3): t(a[i],a[i+1],json.loads(a[i+2]))
