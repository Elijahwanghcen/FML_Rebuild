"""coord_fix.py: New Jersey positions that sat on a neighbour (found 2026-12-16). Source: state parcel of the exact address, named map footprint, or the manager's page."""
import json,math
X={"Atlantic at Newport":(40.726701,-74.030927,"parcel 31 River Court"),"Waterside Square North at Newport":(40.728687,-74.03282,"named footprint"),"Waterside Square South at Newport":(40.72793,-74.032546,"named footprint"),
"East Hampton at Newport":(40.727689,-74.030895,"named footprint"),"Southampton at Newport":(40.727441,-74.031691,"named footprint"),"Parkside West at Newport":(40.730305,-74.033927,"named footprint"),"Parkside East at Newport":(40.729757,-74.03349,"named footprint"),
"Haus25":(40.717487,-74.038243,"named footprint"),"The Morgan at Provost Square":(40.7204,-74.040622,"named footprint"),"Grove Pointe":(40.719792,-74.041892,"named footprint"),"351 Marin":(40.721195,-74.04147,"named footprint"),"The Hendrix":(40.720558,-74.041565,"named footprint"),
"Observer Park":(40.73611,-74.032658,"named footprint"),"3 Journal Square":(40.734023,-74.064068,"named footprint"),"50 Columbus":(40.718901,-74.039513,"named footprint"),"The Journal":(40.731573,-74.063498,"parcel 36 Journal Sq"),"70 Greene":(40.71482,-74.034675,"parcel 70 Greene St"),
"Hudson House West":(40.73261,-74.047346,"parcel 325 Fifteenth St"),"Hudson House East":(40.732488,-74.046671,"parcel 315 Fifteenth St"),"Radio Lofts":(40.733224,-74.04664,"parcel 316 Fifteenth St")}
d=lambda a,b,c,e:math.hypot((a-c)*111000,(b-e)*84300)
for f in('roster_enrich.json','roster_final.json'):
    R=json.load(open(f)); n=0
    for b in R:
        x=X.get(b['canonical_name'])
        if x and (b['lat'],b['lng'])!=x[:2]:
            m=round(d(b['lat'],b['lng'],x[0],x[1])); print(b['canonical_name'],'moved',m) if f=='roster_enrich.json' else None
            b.update(lat=x[0],lng=x[1],coord_method='footprint_centroid' if 'foot' in x[2] else 'parcel_centroid',coord_source=x[2],coord_review=False); n+=1
            b['dist_campus_m']=round(d(x[0],x[1],40.7291,-73.9972)) if isinstance(b.get('dist_campus_m'),(int,float)) else b.get('dist_campus_m')
    json.dump(R,open(f,'w'),indent=1,ensure_ascii=False); print(f,n)
