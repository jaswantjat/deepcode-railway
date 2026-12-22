# DeepCode on Railway

Runs [HKUDS DeepCode](https://github.com/HKUDS/DeepCode) v2.5.0 as a private web app on Railway.

- **One password.** `DEEPCODE_PASSWORD` is generated at deploy (find it in the service's Variables tab). Your browser's password manager can save it.
- **No token copy-paste.** After the password step, the gateway asks DeepCode for its one-time (60-second) sign-in ticket and opens DeepCode Web with it.
- **Browser terminal** at `/terminal` (ttyd + tmux, one persistent session). Set `DEEPCODE_TERMINAL=off` to disable it.
- **Persistent data.** Mount a volume at `/data`. `HOME=/data`; projects live in `/data/projects`.

## How it works

```
Browser ──HTTPS──> Caddy (:PORT)
   /healthz     public readiness check (DeepCode /health/ready)
   /login       password prompt -> gate cookie + one-time DeepCode Web ticket
   / /index.html /terminal   need the gate cookie (else -> /login)
   /auth/* /api/* /assets/*  DeepCode's own ticket/session checks
                            ──> DeepCode service on 127.0.0.1:3081 (Host/Origin rewritten)
                            ──> ttyd on 127.0.0.1:7681
```

DeepCode's page sends its own `Authorization: Bearer` header and no cookies, so the password check cannot sit on its API routes; those routes stay protected by DeepCode's own one-time tickets and sessions. DeepCode's management routes (`/control/*`) are not reachable from outside.

## Variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `DEEPCODE_PASSWORD` | generated | The one password |
| `DEEPCODE_USERNAME` | `deepcode` | Username for the password prompt |
| `DEEPCODE_TERMINAL` | `on` | `off` removes the browser terminal |
| `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `DEEPSEEK_API_KEY`, `GEMINI_API_KEY` | empty | Optional model keys; you can also add one in DeepCode's Settings |

## Notes

- DeepCode Web sessions last 12 hours and reset when the service restarts; opening the app again signs you back in automatically.
- Paper2Code: open a project folder (for example `/data/projects/paper`), then type `/paper` in the chat.
- DeepCode's Linux sandbox (bubblewrap) is not installed, because Railway containers are unprivileged. Commands run directly in the container, so only give access to people you trust.

Not affiliated with HKUDS or Railway.
