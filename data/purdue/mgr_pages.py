"""Text of local managers' own building pages (curl, cached): python3 mgr_pages.py <tag> <url>... -> cache/mgr/<tag>__<slug>.html + print."""
import html,re,subprocess,sys
from pathlib import Path
C=Path(__file__).resolve().parent/"cache/mgr"; C.mkdir(exist_ok=True)
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"
def page(tag,u):
    f=C/(tag+"__"+re.sub(r"[^a-z0-9]+","-",u.split("://")[1].lower()).strip("-")[-90:]+".html")
    if not f.exists() or f.stat().st_size<3000: subprocess.run(["curl","-sL","-m","50","-A",UA,u,"-o",str(f)])
    return f.read_text(errors="ignore") if f.exists() else ""
def lines(h):
    t=re.sub(r"<(script|style|noscript).*?</\1>"," ",h,flags=re.S)
    return [re.sub(r"\s+"," ",html.unescape(x)).strip() for x in re.sub(r"<[^>]+>","\n",t).split("\n") if x.strip()]
if __name__=="__main__":
    for u in sys.argv[2:]:
        L=lines(page(sys.argv[1],u)); print("==",u,len(L)); print(" / ".join(L)[:int(1500)])
