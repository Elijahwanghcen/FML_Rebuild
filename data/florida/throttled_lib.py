import subprocess,threading
S=threading.BoundedSemaphore(int(__import__("os").environ.get("MAXR","3"))); _run=subprocess.run
def run(cmd,*a,**k):
    if isinstance(cmd,(list,tuple)) and cmd and str(cmd[0]).endswith('node'):
        with S: return _run(cmd,*a,**k)
    return _run(cmd,*a,**k)
subprocess.run=run
