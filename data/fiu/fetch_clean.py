"""Crawl pages of the seven sites that refuse plain scripts: each page loaded once through render_clean.js, 8 s apart, stop at a refusal."""
import json,subprocess,time,sys
from pathlib import Path
D=Path(__file__).parent; A=D.parent.parent/'aggregator'; import os
U='https://{h}.prospectportal.com/miami/{s}/'
upm=lambda h,s:dict(home=U.format(h=h,s=s)+'conventional/',floorplans=U.format(h=h,s=s)+'conventional/',amenities=U.format(h=h,s=s)+'amenities/',gallery=U.format(h=h,s=s)+'photos/')
av='https://www.advenirliving.com/universitypark/miami/advenir-at-university-park/'
S={'royal-palms':upm('royalpalmsapt','royal-palms-apartments'),'international-club-apartments':upm('internationalclubapt','international-club-apartments'),
'lago-club':upm('lagoclubapartments','lago-club-apartments'),'fontainebleau-milton-apartments':upm('fontainebleaumiltonapartments','fontainebleau-milton-apartments'),
'advenir-at-university-park':dict(home=av+'conventional/',floorplans=av+'conventional/',amenities=av+'amenities/',gallery=av+'photos/'),
'art-88':dict(home='https://art88.trionliving.com/floorplans',floorplans='https://art88.trionliving.com/floorplans',amenities='https://art88.trionliving.com/amenities',gallery='https://art88.trionliving.com/photogallery'),
'alameda-west':dict(home='https://www.alameda-west.com/',floorplans='https://www.alameda-west.com/floorplans',amenities='https://www.alameda-west.com/amenities',gallery='https://www.alameda-west.com/photogallery')}
ONE=Path(sys.argv[1]); HAVE={'royal-palms':'royal','international-club-apartments':'intl','lago-club':'lago','fontainebleau-milton-apartments':'milton','advenir-at-university-park':'advenir','art-88':'art88','alameda-west':'alameda'}
np=subprocess.run(['npm','root','-g'],capture_output=True,text=True).stdout.strip()
for k,pg in S.items():
    rd=D/'raw'/k; rd.mkdir(exist_ok=True); home=(ONE/(HAVE[k]+'.html')).read_text(); ok={}
    for n,u in pg.items():
        f=rd/f'{n}.html'
        if u==pg['home']: f.write_text(home); ok[n]=u; continue
        r=subprocess.run(['node',str(A/'render_clean.js'),u,str(f)],capture_output=True,text=True,env={**os.environ,'NODE_PATH':np},timeout=150)
        print(k,n,r.returncode,(r.stderr or '').strip()[:100],f.stat().st_size if f.exists() and r.returncode==0 else '',flush=True)
        if r.returncode==7: break
        if r.returncode==0: ok[n]=u
        time.sleep(8)
    (rd/'meta.json').write_text(json.dumps({'slug':k,'seed':pg['home'],'pages':ok,'platforms':[],'status':'ok'},indent=1))
