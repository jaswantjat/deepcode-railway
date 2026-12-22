#!/bin/sh
set -eu
: "${PORT:=8080}"
export PORT
export HOME=/data
mkdir -p /data/projects "${DEEPCODE_HOME:-/data/.deepcode}"

if [ -z "${DEEPCODE_PASSWORD:-}" ]; then
  echo "DEEPCODE_PASSWORD is empty. Set it in the service Variables tab." >&2
  exit 1
fi
export DEEPCODE_USERNAME="${DEEPCODE_USERNAME:-deepcode}"
DEEPCODE_PASSWORD_HASH="$(caddy hash-password --plaintext "$DEEPCODE_PASSWORD")"
export DEEPCODE_PASSWORD_HASH
# Fresh per boot: a redeploy or restart asks for the password once more.
DEEPCODE_GATE_TOKEN="$(python3 -c 'import secrets;print(secrets.token_urlsafe(32))')"
export DEEPCODE_GATE_TOKEN

# Browser terminal: one persistent tmux session, only reachable through Caddy.
if [ "${DEEPCODE_TERMINAL:-on}" != "off" ]; then
  ( while true; do
      ttyd -i 127.0.0.1 -p 7681 -b /terminal -W -t titleFixed=DeepCode \
        tmux new-session -A -s main -c /data/projects
      sleep 2
    done ) &
fi

# Ticket helper: turns a passed password check into a DeepCode Web sign-in.
python3 /opt/gateway/ticket_helper.py &

# Start DeepCode's local service (127.0.0.1 only) before Caddy takes traffic.
cd /data/projects
deepcode web --no-open --json --port "${DEEPCODE_INTERNAL_PORT:-3081}" >/dev/null || true

exec caddy run --config /opt/gateway/Caddyfile --adapter caddyfile
