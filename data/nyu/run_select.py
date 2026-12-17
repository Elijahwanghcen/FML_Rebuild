"""run_select.py: select_roster for NYU, with the footprint centroid computed around a local origin. aggregator/geo.py multiplies raw
longitudes (6e6 m) and loses tens of metres on small polygons (24 Jane Street landed 125 m away)."""
import sys,json,math;sys.path.insert(0,'../../aggregator')
import geo, select_roster as S
def ac(ring,lat0):
    ox,oy=ring[0]; kx,ky=111320.0*math.cos(math.radians(lat0)),111320.0; a=cx=cy=0.0
    for (x1,y1),(x2,y2) in zip(ring,ring[1:]):
        X1,Y1,X2,Y2=(x1-ox)*kx,(y1-oy)*ky,(x2-ox)*kx,(y2-oy)*ky; c=X1*Y2-X2*Y1; a+=c; cx+=(X1+X2)*c; cy+=(Y1+Y2)*c
    if abs(a)<1e-9: return 0.0,(oy,ox)
    a*=.5; return abs(a),(oy+cy/(6*a)/ky,ox+cx/(6*a)/kx)
geo._area_centroid=ac
S.main('nyu',400)
R=json.load(open('roster_final.json')); print([(r['canonical_name'],r['pin_vs_final_m'],r.get('footprint_m2')) for r in R if r['pin_vs_final_m']>35])
