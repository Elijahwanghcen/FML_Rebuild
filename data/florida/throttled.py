"""Run one aggregator step with at most 3 node renders at a time for this campus: python3 throttled.py <module> <args...>"""
import sys,subprocess,threading,runpy
from pathlib import Path
A=Path(__file__).resolve().parents[2]/'aggregator'; sys.path.insert(0,str(A))
S=threading.BoundedSemaphore(int(__import__("os").environ.get("MAXR","3"))); _run=subprocess.run
def run(cmd,*a,**k):
    if isinstance(cmd,(list,tuple)) and cmd and str(cmd[0]).endswith('node'):
        with S: return _run(cmd,*a,**k)
    return _run(cmd,*a,**k)
subprocess.run=run
t=sys.argv[1]; p=Path(t) if t.endswith('.py') else A/(t+'.py'); sys.argv=[str(p)]+sys.argv[2:]
runpy.run_path(str(p),run_name='__main__')
