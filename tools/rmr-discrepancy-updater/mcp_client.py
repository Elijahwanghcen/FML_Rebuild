"""Minimal MCP (streamable HTTP) client. Reads auth headers from ~/.claude.json in-process; never prints them."""
import json, os, urllib.request, itertools

READ_ONLY_HINTS = ("list", "get", "search", "read", "fetch", "describe", "find", "query", "show")

def _cfg():
    d = json.load(open(os.path.expanduser("~/.claude.json")))
    def find(o):
        if isinstance(o, dict):
            if "mcpServers" in o and isinstance(o["mcpServers"], dict) and "rmr" in o["mcpServers"]:
                return o["mcpServers"]["rmr"]
            for v in o.values():
                r = find(v)
                if r: return r
    return find(d)

class MCP:
    def __init__(self):
        c = _cfg()
        self.url = c["url"]
        self._h = dict(c.get("headers", {}))
        self.session = None
        self._ids = itertools.count(1)

    def _connect(self):
        """Open the TLS connection BEFORE any request bytes are sent. Only this phase is retried:
        a handshake failure means the server never received anything, so retrying cannot duplicate a write."""
        import http.client, ssl, time
        from urllib.parse import urlsplit
        u = urlsplit(self.url)
        last = None
        for i in range(8):
            conn = http.client.HTTPSConnection(u.hostname, u.port or 443, timeout=60, context=ssl.create_default_context())
            try:
                conn.connect(); return conn, (u.path or "/") + (("?" + u.query) if u.query else "")
            except (OSError, ssl.SSLError) as e:
                last = e; conn.close(); time.sleep(min(3 * (i + 1), 15))
        raise ConnectionError(f"could not establish TLS connection after 8 tries: {type(last).__name__}")

    def _post(self, payload):
        h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
             "User-Agent": "Mozilla/5.0 rmr-discrepancy-updater", **self._h}
        if self.session: h["Mcp-Session-Id"] = self.session
        conn, path = self._connect()
        try:
            conn.request("POST", path, body=json.dumps(payload).encode(), headers=h)  # sent exactly once
            r = conn.getresponse()
            if r.status >= 400 and r.status != 202:
                raise RuntimeError(f"HTTP {r.status} from MCP server")
            sid = r.headers.get("Mcp-Session-Id")
            if sid: self.session = sid
            body = r.read().decode()
            ctype = r.headers.get("Content-Type", "")
        finally:
            conn.close()
        if not body.strip(): return None
        if "text/event-stream" in ctype:
            out = None
            for line in body.splitlines():
                if line.startswith("data:"):
                    out = json.loads(line[5:].strip())
            return out
        return json.loads(body)

    def rpc(self, method, params=None):
        r = self._post({"jsonrpc": "2.0", "id": next(self._ids), "method": method, "params": params or {}})
        if r and "error" in r: raise RuntimeError(f"{method}: {r['error']}")
        return r.get("result") if r else None

    def init(self):
        import time
        for i in range(4):
            try:
                res = self.rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
                                      "clientInfo": {"name": "rmr-discrepancy-updater", "version": "0.1"}}); break
            except Exception:
                if i == 3: raise
                time.sleep(5 * (i + 1))
        try: self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})
        except Exception: pass
        return res

    def tools(self):
        out, cur = [], None
        while True:
            r = self.rpc("tools/list", {"cursor": cur} if cur else {})
            out += r.get("tools", []); cur = r.get("nextCursor")
            if not cur: return out

    READ_ONLY_TOOLS = {"search_listings", "get_listing", "list_listing_edits", "list_guides", "list_videos",
                       "search_buildings", "get_contribution", "list_contributions", "list_reports"}

    def call(self, name, args, allow_write=False):
        # Reads are allowlisted by name (all have readOnlyHint true in tools/list). Anything else needs allow_write.
        if name not in self.READ_ONLY_TOOLS and not allow_write:
            raise PermissionError(f"refusing non-read tool {name} without allow_write")
        tries = 1 if allow_write and name not in self.READ_ONLY_TOOLS else 4  # never auto-retry a write
        for i in range(tries):
            try:
                r = self.rpc("tools/call", {"name": name, "arguments": args}); break
            except (OSError, Exception) as e:
                if isinstance(e, (PermissionError, RuntimeError)) or i == tries - 1: raise
                import time; time.sleep(2 * (i + 1))
        texts = [c.get("text") for c in (r or {}).get("content", []) if c.get("type") == "text"]
        if r and r.get("isError"):
            raise RuntimeError(f"{name} returned an error: " + " ".join(t or "" for t in texts)[:500])
        if r and r.get("structuredContent") is not None: return r["structuredContent"]
        if len(texts) == 1:
            try: return json.loads(texts[0])
            except Exception: return texts[0]
        return texts
