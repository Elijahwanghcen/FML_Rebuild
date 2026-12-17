import glob,re
rx=re.compile(r'just a moment|cf-challenge|attention required|access denied|captcha-delivery|are you a human|px-captcha|verify you are human|security check',re.I)
for f in glob.glob('/Users/elijahwangchen/FML_rebuild/data/nyu/cache/pages/*'):
    h=open(f,errors='replace').read()
    m=rx.search(h)
    if m:
        t=re.search(r'(?is)<title[^>]*>(.*?)</title>',h); c=re.search(r'(?:canonical"? href|og:url"? content)="([^"]+)',h)
        print(f[-30:],len(h),repr(h[max(0,m.start()-50):m.end()+30])[:130],'|',t and t[1].strip()[:50],'|',c and c[1])
