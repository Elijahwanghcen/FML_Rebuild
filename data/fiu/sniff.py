"""guarded network sniff: python3 sniff.py name url"""
import sys,subprocess,json,os
from pathlib import Path
A=Path('/Users/elijahwangchen/FML_rebuild/aggregator'); sys.path.insert(0,str(A)); import common
out=Path('/Users/elijahwangchen/FML_rebuild/data/fiu/cache/sniff'); out.mkdir(exist_ok=True)
root=subprocess.run(['npm','root','-g'],capture_output=True,text=True).stdout.strip()
for pair in sys.argv[1:]:
    n,u=pair.split('=',1)
    try: subprocess.run(['node',str(A/'fingerprint.js'),u,n,str(out)],capture_output=True,text=True,timeout=110,env={**os.environ,'NODE_PATH':root})
    except subprocess.TimeoutExpired: print(n,'timeout'); continue
    f=out/(n+'.json')
    if not f.exists(): print(n,'no result'); continue
    d=json.load(open(f)); print('##',n,d.get('final_url'),d.get('title'),d.get('error'))
    NOISE=('google','doubleclick','cookielaw','onetrust','launchdarkly','parastorage','wix.com','wixapps','facebook','clarity','fatwin','meetelise','web-2-tel','hotjar','tiktok','cdn-cgi','analytics')
    for c in [c for c in d.get('network',[]) if not any(x in str(c.get('url')) for x in NOISE)]: print('  ',str(c.get('url'))[:170],'|',c.get('status'),str(c.get('sample') or c.get('body') or c.get('preview') or '')[:160].replace('\n',' '))
