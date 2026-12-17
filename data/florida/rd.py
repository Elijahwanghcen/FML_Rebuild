import sys,re; sys.path.insert(0,'../../aggregator')
import throttled_lib, listing_adapters as LA
from webtext import to_text
def rd(u,r=1):
    h=LA._rendered(u) if r else LA.HX.fetch(u); return h,re.sub(r'\s+',' ',to_text(h,keep_links=False))
if __name__=='__main__':
    h,t=rd('https://www.condosingainesville.com/terms-of-use',0); print(len(t),t[:200]); 
    for m in re.finditer(r'(?i)automat|scrap|robot|crawl|reproduc|personal,? non|non-?commercial|copy|photograph|image|permission|written consent|database|\bIDX\b|MLS',t): print('..',t[max(0,m.start()-110):m.end()+150])
    for u in('https://www.liveparkave.com/','https://www.liveparkave.com/floorplans','https://www.chelsealivingfl.com/','https://www.chelsealivingfl.com/floorplans','https://www.towneparc.com/','https://www.towneparc.com/flexfloorplan/3749/7524/S'):
        try: h,t=rd(u)
        except Exception as e: print('ERR',u,str(e)[:100]); continue
        print('\n##',u,len(h),len(t),'CHECK' if re.search(r'(?i)captcha|verify you are human|just a moment|access denied|attention required',h[:20000]+t[:800]) else 'ok',t[:260],'|',re.findall(r'.{50}\$[\d,]{3,}.{30}',t)[:6],[x for x in dict.fromkeys(re.findall(r'href="([^"]+)"',h)) if re.search('floor|avail',x,re.I)][:6])
