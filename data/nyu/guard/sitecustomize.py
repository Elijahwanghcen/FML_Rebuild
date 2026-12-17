"""NYU runs (source env.sh); copied from data/washington/guard. Stop at any bot check, by every route.
A challenge page seen by plain HTTP, curl or the browser puts the host in blocked_hosts.json and no route asks it again.
A bare 403 with no challenge (a site refusing scripts) may still get its one browser load (Elijah, 2026-12-15)."""
import io, json, os, re, subprocess, threading, time, urllib.error, urllib.request, urllib.response
from pathlib import Path
from urllib.parse import urlparse
os.environ["FML_STOP_AT_CHALLENGE"] = "1"; os.environ["FML_ALLOW_HEADED"] = "0"
REG = Path(__file__).resolve().parents[1] / "blocked_hosts.json"
RX = re.compile(r"<title>\s*(just a moment|attention required|access denied|pardon our interruption|robot check)|captcha-delivery\.com|"
                r"_Incapsula_Resource|px-captcha|cf_chl_opt|couldn.t verify your browser|verify(ing)? you are (a )?human|"
                r"performing security verification|blocked_bot_wall", re.I)
_lock = threading.Lock(); _run, _open = subprocess.run, urllib.request.urlopen
def host(u): return urlparse(u).netloc.lower()
def load():
    try: return json.loads(REG.read_text())
    except Exception: return {}
def block(u, why):
    h = host(u)
    with _lock:
        d = load()
        if h and h not in d:
            d[h] = {"reason": why, "url": u.split("?")[0], "ts": time.strftime("%m-%d %H:%M")}
            t = REG.with_suffix(f".{os.getpid()}.tmp"); t.write_text(json.dumps(d, indent=1)); t.replace(REG)
def urlopen(req, *a, **k):
    u = req if isinstance(req, str) else req.full_url
    if host(u) in load(): raise urllib.error.HTTPError(u, 403, "guard: host showed a bot check", {}, io.BytesIO(b""))
    try: r = _open(req, *a, **k)
    except urllib.error.HTTPError as e:
        body = b""
        try: body = e.read()
        except Exception: pass
        if (e.headers and (e.headers.get("cf-mitigated") or "") == "challenge") or RX.search(body[:200000].decode("utf8", "replace")): block(u, f"plain HTTP {e.code} with a bot check page")
        raise urllib.error.HTTPError(u, e.code, e.msg, e.headers, io.BytesIO(body))
    if "text/html" not in (r.headers.get("Content-Type") or ""): return r
    body = r.read(); t = body[:60000]
    if t[:2] == b"\x1f\x8b":
        import gzip
        try: t = gzip.decompress(body)[:60000]
        except Exception: t = b""
    if RX.search(t.decode("utf8", "replace")): block(u, "plain HTTP 200 with a bot check page")
    return urllib.response.addinfourl(io.BytesIO(body), r.headers, r.geturl(), getattr(r, "status", 200))
urllib.request.urlopen = urlopen
def run(args, *a, **k):
    if isinstance(args, (list, tuple)) and len(args) > 1 and str(args[1]).endswith(("render.js", "render_clean.js")): args = [args[0], str(REG.parent / "render_cdp.js"), *args[2:4]]   # shared reader that stops at any refusal
    prog = os.path.basename(str(args[0])) if isinstance(args, (list, tuple)) and args else ""
    if prog not in ("node", "curl"): return _run(args, *a, **k)
    u = next((m[0] for x in args[1:] for m in [re.search(r"https?://[^\s\"'\\]+", str(x))] if m and "127.0.0.1" not in m[0]), None)
    if u and host(u) in load():
        e = "" if (k.get("text") or k.get("universal_newlines") or k.get("encoding")) else b""
        return subprocess.CompletedProcess(args, 22, e, e)
    if prog == "node":
        import fcntl   # at most 4 browser loads at once over all nyu processes
        while True:
            for i in range(4):
                f = open(REG.parent / "cache" / f"slot{i}.lock", "w")
                try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); break
                except OSError: f.close(); f = None
            if f: break
            time.sleep(0.5)
        try: r = _run(args, *a, **k)
        finally: f.close()
    else: r = _run(args, *a, **k)
    if u:
        out = r.stdout or ""; out = out.decode("utf8", "replace") if isinstance(out, bytes) else out
        sv = next((str(x) for x in args[2:] if str(x).endswith(".html") and os.path.exists(str(x))), None)
        er = r.stderr or ""; er = er.decode("utf8", "replace") if isinstance(er, bytes) else er
        gone = re.search(r"bot check (404|410|5\d\d) ", er) is not None   # a missing page is not a bot check
        if (r.returncode == 7 and not gone) or RX.search(out[:60000] + (Path(sv).read_text(errors="replace")[:60000] if sv else "")):
            block(u, f"{prog} load landed on a bot check")
            if sv: os.unlink(sv)
    return r
subprocess.run = run
