"""Issue DeepCode Web sign-in links for visitors who already passed Caddy's password check.

/login (behind Caddy basic auth) sets the gate cookie and hands the browser a one-time
DeepCode Web ticket. / reuses a still-valid DeepCode Web session when there is one.

Listens on 127.0.0.1 only; Caddy is the sole way in.
"""
import json
import os
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = os.environ.get("DEEPCODE_INTERNAL_PORT", "3081")
GATE = os.environ["DEEPCODE_GATE_TOKEN"]
GATE_COOKIE = f"dcgate={GATE}; Path=/; HttpOnly; SameSite=Lax; Max-Age=43200"
SESSION_KEY = "deepcode.web.session.v1"

LANDING = """<!doctype html><meta charset=utf-8><title>DeepCode</title>
<meta name=viewport content="width=device-width,initial-scale=1">
<style>body{font:16px system-ui;display:grid;place-items:center;height:100vh;margin:0;background:#0f1115;color:#ddd}</style>
<p>Opening DeepCode&hellip;</p>
<script>
(async () => {
  const key = %s;
  const s = localStorage.getItem(key);
  if (s) {
    try {
      const r = await fetch('/api/session', {headers: {Authorization: 'Bearer ' + s}, cache: 'no-store'});
      if (r.ok) { location.replace('/index.html'); return; }
    } catch (e) {}
    localStorage.removeItem(key);
  }
  location.replace('/login');
})();
</script>""" % json.dumps(SESSION_KEY)


def issue_ticket():
    out = subprocess.run(
        ["deepcode", "web", "--no-open", "--json", "--port", PORT],
        capture_output=True, text=True, timeout=60, cwd="/data/projects",
    )
    data = json.loads(out.stdout.strip().splitlines()[-1])
    if "url" not in data:
        raise RuntimeError(data.get("error") or out.stderr[-300:])
    return data["url"].split("#ticket=", 1)[1]


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body=b"", headers=()):
        self.send_response(code)
        self.send_header("Cache-Control", "no-store")
        for k, v in headers:
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _gate_cookie(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        # Railway serves over HTTPS; plain-HTTP localhost is only for local testing.
        return GATE_COOKIE if host in ("localhost", "127.0.0.1") else GATE_COOKIE + "; Secure"

    def do_GET(self):
        if self.path == "/":
            self._send(200, LANDING.encode(), [("Content-Type", "text/html; charset=utf-8")])
        elif self.path.startswith("/login"):
            try:
                ticket = issue_ticket()
            except Exception as exc:  # shown to the signed-in owner only
                self._send(503, f"DeepCode is still starting, reload in a few seconds. ({exc})".encode(),
                           [("Content-Type", "text/plain; charset=utf-8"), ("Retry-After", "3")])
                return
            self._send(302, b"", [("Location", "/index.html#ticket=" + ticket), ("Set-Cookie", self._gate_cookie())])
        else:
            self._send(404, b"not found")

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 3090), Handler).serve_forever()
