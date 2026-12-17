import json,re
from collections import Counter,defaultdict
from pq import near
def names(la,ln,d=0.0032):
    o=defaultdict(Counter)
    for x in near(la,ln,d):
        if x['DOR_UC'] in('004','04'): o[re.sub(r'\s+(#|UNIT|APT|BLDG).*$','',x['PHY_ADDR1'] or '').strip()][re.split(r' (?:PER|OR|PH|PHASE|CB|CONDO|CONDOMIN\w*|UNIT|DB|PB)\b',x['S_LEGAL'] or '')[0][:34]]+=1
    return o
if __name__=='__main__':
    for lab,la,ln in(('Bivens',29.6275,-82.3402),('SW35Pl',29.6203,-82.3674),('CampusPoint',29.64257,-82.33497),('MillRun/Marchwood',29.6345,-82.3905),('Marchwood2',29.6335,-82.3965)):
        o=names(la,ln); g=defaultdict(list)
        for a,c in o.items(): g[c.most_common(1)[0][0]].append(a)
        print('##',lab); [print('  ',k,len(v),sorted(v)[:9]) for k,v in sorted(g.items(),key=lambda z:-len(z[1]))[:9]]
