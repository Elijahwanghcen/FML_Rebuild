import sys,re,html
def text(p):
    t=open(p,errors='ignore').read() if not p.startswith('<') else p
    t=re.sub(r'(?s)<(script|style|noscript|svg)\b.*?</\1>',' ',t); t=re.sub(r'(?i)<(br|/p|/div|/li|/h\d|/tr|/td)[^>]*>','\n',t)
    t=html.unescape(re.sub(r'<[^>]+>',' ',t)); return re.sub(r'\s*\n\s*','\n',re.sub(r'[ \t\xa0]+',' ',t)).strip()
if __name__=='__main__':
    for p in sys.argv[1:]: print('=====',p.split('pages/')[-1]); print(re.sub(r'\n',' | ',text(p)))
