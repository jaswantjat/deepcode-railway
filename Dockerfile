# DeepCode on Railway: Caddy password gate + automatic DeepCode Web sign-in + browser terminal
FROM caddy:2.8.4 AS caddy

FROM python:3.12-slim-bookworm
ARG DEEPCODE_VERSION=2.5.0
ARG TTYD_VERSION=1.7.7

RUN apt-get update \
 && apt-get install -y --no-install-recommends tmux git curl ca-certificates tini procps less nano \
 && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL -o /usr/local/bin/ttyd "https://github.com/tsl0922/ttyd/releases/download/${TTYD_VERSION}/ttyd.x86_64" \
 && chmod +x /usr/local/bin/ttyd
COPY --from=caddy /usr/bin/caddy /usr/local/bin/caddy
RUN pip install --no-cache-dir "deepcode-hku==${DEEPCODE_VERSION}"

COPY gateway/ /opt/gateway/
RUN chmod +x /opt/gateway/start.sh

# Everything DeepCode keeps (sessions, settings, keys, projects) lives on the /data volume.
ENV HOME=/data \
    DEEPCODE_HOME=/data/.deepcode \
    DEEPCODE_INTERNAL_PORT=3081 \
    PYTHONUNBUFFERED=1
EXPOSE 8080
ENTRYPOINT ["tini", "--"]
CMD ["/opt/gateway/start.sh"]
