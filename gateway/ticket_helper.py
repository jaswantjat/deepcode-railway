"""Gateway helper for DeepCode on Railway. Listens on 127.0.0.1 only; Caddy is the way in.

/open/<token>   private access link: remember this device, then sign in to DeepCode Web
/login          password fallback (Caddy asks for the password first)
/welcome        shown to browsers that are not remembered yet
/               reuse a live DeepCode Web session, or get a new one silently
/start          ask DeepCode for a one-time ticket and open DeepCode Web with it
/index.html     DeepCode's page plus a small script that renews an expired session
"""
import hmac
import json
import os
import subprocess
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = os.environ.get("DEEPCODE_INTERNAL_PORT", "3081")
GATE = os.environ["DEEPCODE_GATE_TOKEN"]
ACCESS = os.environ.get("DEEPCODE_ACCESS_TOKEN", "")
SESSION_KEY = "deepcode.web.session.v1"
REMEMBER = 30 * 24 * 3600

PAGE = """<!doctype html><html lang=en><meta charset=utf-8><title>DeepCode</title>
<meta name=viewport content="width=device-width,initial-scale=1">%s
<style>body{font:16px/1.5 system-ui,sans-serif;display:grid;place-items:center;min-height:100vh;margin:0;background:#111315;color:#e8e8e8}
main{max-width:30rem;padding:2rem}h1{font-size:1.4rem;margin:0 0 .5rem}a.b{display:inline-block;margin-top:1rem;padding:.6rem 1rem;border-radius:.5rem;background:#e8e8e8;color:#111;text-decoration:none}code{background:#24272b;padding:.1rem .3rem;border-radius:.25rem}</style>
<main>%s</main></html>"""

WELCOME = PAGE % ("", """<h1>DeepCode is running</h1>
<p>Open your private access link to sign in with one click. It is in Railway: this service &rarr; <b>Variables</b> &rarr; <code>DEEPCODE_ACCESS_URL</code>.</p>
<p>This browser will then be remembered for 30 days.</p>
<a class=b href="/login">Sign in with password instead</a>""")

LANDING = PAGE % ("", """<p>Opening DeepCode&hellip;</p>
<script src="/gateway/landing.js"></script>""")

STARTING = PAGE % ('<meta http-equiv="refresh" content="3">', "<p>DeepCode is starting. This page will continue by itself&hellip;</p>")

LANDING_JS = """(async () => {
  const key = %s;
  const s = localStorage.getItem(key);
  if (s) {
    try {
      const r = await fetch('/api/session', {headers: {Authorization: 'Bearer ' + s}, cache: 'no-store', credentials: 'omit'});
      if (r.ok) { location.replace('/index.html'); return; }
    } catch (e) {}
    localStorage.removeItem(key);
  }
  location.replace('/start');
})();""" % json.dumps(SESSION_KEY)

# Renews DeepCode Web's 12-hour session (and after restarts) without any prompt.
KEEPALIVE_JS = """(() => {
  const key = %s;
  let busy = false;
  async function check() {
    const s = localStorage.getItem(key);
    if (!s || busy) return;
    busy = true;
    try {
      const r = await fetch('/api/session', {headers: {Authorization: 'Bearer ' + s}, cache: 'no-store', credentials: 'omit'});
      if (r.status === 401) { localStorage.removeItem(key); location.replace('/start'); }
    } catch (e) {} finally { busy = false; }
  }
  setInterval(check, 20000);
  setTimeout(check, 3000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) check(); });
  window.addEventListener('online', check);
})();""" % json.dumps(SESSION_KEY)


def issue_ticket():
    out = subprocess.run(
        ["deepcode", "web", "--no-open", "--json", "--port", PORT],
        capture_output=True, text=True, timeout=60, cwd="/data/projects",
    )
    data = json.loads(out.stdout.strip().splitlines()[-1])
    if "url" not in data:
        raise RuntimeError(data.get("error") or out.stderr[-300:])
    return data["url"].split("#ticket=", 1)[1]


def deepcode_index():
    req = urllib.request.Request(
        f"http://127.0.0.1:{PORT}/index.html",
        headers={"Host": f"127.0.0.1:{PORT}", "Origin": f"http://127.0.0.1:{PORT}"},
    )
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.read().decode(), r.headers.get("Content-Security-Policy")


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body=b"", ctype="text/html; charset=utf-8", headers=()):
        if isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        if body:
            self.send_header("Content-Type", ctype)
        for k, v in headers:
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _remember(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        cookie = f"dcgate={GATE}; Path=/; HttpOnly; SameSite=Lax; Max-Age={REMEMBER}"
        # Railway serves over HTTPS; plain-HTTP localhost is only for local testing.
        return ("Set-Cookie", cookie if host in ("localhost", "127.0.0.1") else cookie + "; Secure")

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path.startswith("/open/"):
            token = path[len("/open/"):]
            if ACCESS and hmac.compare_digest(token.encode(), ACCESS.encode()):
                self._send(302, headers=[("Location", "/start"), self._remember()])
            else:
                time.sleep(1)
                self._send(404, "Unknown link")
        elif path == "/login":
            self._send(302, headers=[("Location", "/start"), self._remember()])
        elif path == "/welcome":
            self._send(200, WELCOME)
        elif path == "/":
            self._send(200, LANDING)
        elif path == "/gateway/landing.js":
            self._send(200, LANDING_JS, "text/javascript; charset=utf-8")
        elif path == "/gateway/keepalive.js":
            self._send(200, KEEPALIVE_JS, "text/javascript; charset=utf-8")
        elif path == "/start":
            try:
                ticket = issue_ticket()
            except Exception:
                self._send(503, STARTING, headers=[("Retry-After", "3")])
                return
            self._send(302, headers=[("Location", "/index.html#ticket=" + ticket)])
        elif path == "/index.html":
            try:
                html, csp = deepcode_index()
            except Exception:
                self._send(503, STARTING, headers=[("Retry-After", "3")])
                return
            html = html.replace("</head>", '<script src="/gateway/keepalive.js"></script></head>', 1)
            self._send(200, html, headers=[("Content-Security-Policy", csp)] if csp else [])
        else:
            self._send(404, "Not found", "text/plain")

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 3090), Handler).serve_forever()
