#!/bin/sh
set -eu
: "${PORT:=8080}"
export PORT
export HOME=/data
mkdir -p /data/projects "${DEEPCODE_HOME:-/data/.deepcode}" /data/.gateway
chmod 700 /data/.gateway

if [ -z "${DEEPCODE_PASSWORD:-}" ]; then
  echo "DEEPCODE_PASSWORD is empty. Set it in the service Variables tab." >&2
  exit 1
fi
export DEEPCODE_USERNAME="${DEEPCODE_USERNAME:-deepcode}"
DEEPCODE_PASSWORD_HASH="$(caddy hash-password --plaintext "$DEEPCODE_PASSWORD")"
export DEEPCODE_PASSWORD_HASH

# "Remember this device" cookie value. Stable across restarts and redeploys (salt lives on
# the volume); changes when DEEPCODE_PASSWORD or DEEPCODE_ACCESS_TOKEN changes, which signs
# every device out.
[ -s /data/.gateway/salt ] || python3 -c 'import secrets;print(secrets.token_hex(32))' > /data/.gateway/salt
chmod 600 /data/.gateway/salt
DEEPCODE_GATE_TOKEN="$(python3 /opt/gateway/gate_token.py)"
export DEEPCODE_GATE_TOKEN

# Browser terminal: one persistent tmux session, only reachable through Caddy.
if [ "${DEEPCODE_TERMINAL:-on}" != "off" ]; then
  ( while true; do
      ttyd -i 127.0.0.1 -p 7681 -b /terminal -W -t titleFixed=DeepCode \
        tmux new-session -A -s main -c /data/projects
      sleep 2
    done ) &
fi

# Gateway helper: access link, landing page, automatic DeepCode Web sign-in.
( while true; do python3 /opt/gateway/ticket_helper.py; sleep 1; done ) &

# Start DeepCode's local service (127.0.0.1 only) before Caddy takes traffic.
cd /data/projects
for attempt in 1 2 3 4; do
  if deepcode web --no-open --json --port "${DEEPCODE_INTERNAL_PORT:-3081}" >/dev/null 2>&1; then break; fi
  echo "Waiting for DeepCode to start (attempt $attempt)..." >&2
  sleep 5
done

exec caddy run --config /opt/gateway/Caddyfile --adapter caddyfile
