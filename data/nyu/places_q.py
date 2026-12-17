"""places_q.py: Text Search for seed rows with no URL (and student-residence sweeps). Results cached in cache/places; spend in places_call_log.csv"""
import sys,json;sys.path.insert(0,'../../aggregator')
from common import places_post,places_spend
cfg={'dir':__import__('pathlib').Path('.').resolve()}
FM='places.id,places.displayName,places.formattedAddress,places.location,places.websiteUri,places.types,places.businessStatus,places.rating,places.userRatingCount'
def q(t,n=3,c=(40.7295,-73.9965),r=9000):
    d=places_post(cfg,'searchText',{'textQuery':t,'pageSize':n,'locationBias':{'circle':{'center':{'latitude':c[0],'longitude':c[1]},'radius':float(r)}}},FM)
    return d.get('places',[])
def show(t,n=3):
    print('##',t)
    for p in q(t,n): print('  ',p['displayName']['text'],'|',p.get('formattedAddress'),'|',p.get('websiteUri'),'|',p.get('rating'),p.get('userRatingCount'),'|',(p.get('types')or[''])[0],p.get('businessStatus') if p.get('businessStatus')!='OPERATIONAL' else '')
if __name__=='__main__':
    L=[l.strip() for l in sys.stdin if l.strip()]; n=int(sys.argv[1]) if len(sys.argv)>1 else 2
    for t in L: show(t,n)
    print('spend',round(places_spend(cfg),2))
