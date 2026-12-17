"""FIU runs only (PYTHONPATH=data/fiu/guard). Stop at bot detection instead of getting past it.
Before any node/browser call, the page's host is asked once over plain HTTP. If it answers with a bot check or refuses
(challenge page, 401/403/429), the browser is not started and the host goes to data/fiu/blocked_hosts.json. If a browser run
itself lands on a challenge, the host is recorded and later attempts (saved-profile / visible-window retries) are skipped."""
import json, os, re, subprocess, threading, urllib.error, urllib.request
from pathlib import Path
from urllib.parse import urlparse
os.environ["FML_ALLOW_HEADED"] = "0"
REG = Path(__file__).resolve().parents[1] / "blocked_hosts.json"
RX = re.compile(r"<title>\s*(just a moment|attention required|access denied|pardon our interruption|robot check)|captcha-delivery\.com|"
                r"_Incapsula_Resource|px-captcha|couldn.t verify your browser|verify(ing)? you are (a )?human|blocked_bot_wall", re.I)
UA = "Mozilla/5.0 (compatible; rental-data-research)"
_lock, _ok, _run = threading.Lock(), set(), subprocess.run

def _load():
    try: return json.loads(REG.read_text())
    except Exception: return {}

def _block(host, why, url):
    with _lock:
        d = _load()
        if host not in d:
            d[host] = {"reason": why, "url": url}
            tmp = REG.with_suffix(f".{os.getpid()}.tmp"); tmp.write_text(json.dumps(d, indent=1)); tmp.replace(REG)

def blocked(url):
    h = urlparse(url).netloc.lower()
    if not h: return False
    if h in _load(): return True
    if h in _ok: return False
    code, body, hdr = 0, "", {}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=20) as r:
            code, body, hdr = r.status, r.read(300000).decode("utf8", "replace"), r.headers
    except urllib.error.HTTPError as e:
        code, hdr = e.code, e.headers
        try: body = e.read(300000).decode("utf8", "replace")
        except Exception: pass
    except Exception:
        _ok.add(h); return False          # DNS/timeout: not a refusal
    if code in (401, 403, 429) or (hdr.get("cf-mitigated") or "") == "challenge" or RX.search(body):
        _block(h, f"plain HTTP {code}: bot check or refusal", url); return True
    _ok.add(h); return False

def run(args, *a, **k):
    if isinstance(args, (list, tuple)) and args and os.path.basename(str(args[0])) == "node":
        u = next((str(x) for x in args[1:] if str(x).startswith("http")), None)
        if u and any(str(x).endswith("render_clean.js") for x in args[1:3]):      # one plain load, no cookies, no retry; stops itself
            r = _run(args, *a, **k)                                              # (Elijah's decision 2026-12-15, QUESTIONS.md item 1)
            if r.returncode == 7: _block(urlparse(u).netloc.lower() + "#clean_load", "one clean browser load was refused or challenged", u)
            return r
        if u and blocked(u):
            e = "" if (k.get("text") or k.get("universal_newlines")) else b""
            return subprocess.CompletedProcess(args, 1, e, e)
        r = _run(args, *a, **k)
        if u:
            out = r.stdout or ""
            out = out.decode("utf8", "replace") if isinstance(out, bytes) else out
            saved = next((str(x) for x in args[2:] if str(x).endswith(".html") and os.path.exists(str(x))), None)
            txt = out[:20000] + (Path(saved).read_text(errors="replace")[:20000] if saved else "")
            if RX.search(txt):
                _block(urlparse(u).netloc.lower(), "browser run landed on a bot check", u)
                if saved: os.unlink(saved)
        return r
    return _run(args, *a, **k)
subprocess.run = run
