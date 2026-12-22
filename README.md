# Deploy and Host DeepCode (HKUDS) on Railway

Self-host [DeepCode](https://github.com/HKUDS/DeepCode), the open-source AI coding agent from HKU Data Intelligence Lab, as your own private web app. You get DeepCode Web, Paper2Code (`/paper`), and a browser terminal, all behind a one-click private access link, with your sessions and projects saved on a volume.

## About Hosting DeepCode

DeepCode is built to run on your own computer: its web interface only accepts connections from that machine and signs you in with a short-lived link printed in a terminal. This template runs DeepCode 2.5.0 in the cloud instead. A small gateway sits in front of it and handles everything that would normally need a terminal:

- **One-click access.** The deploy creates a private link (`DEEPCODE_ACCESS_URL`). Open it once and you land signed in to DeepCode Web. There is no token to copy and paste.
- **Remembers your browser for 30 days**, through restarts and redeploys. DeepCode's own 12-hour web session renews by itself.
- **Password backup.** `DEEPCODE_PASSWORD` (username `deepcode`) works on any device; your browser's password manager can save it.
- **Browser terminal** at `/terminal`: a persistent tmux shell on the same domain.
- **Persistent storage.** Everything lives on a volume at `/data` (`HOME=/data`; projects in `/data/projects`).

## Common Use Cases

- Reproduce a research paper as working code with **Paper2Code**: open a project folder, type `/paper`, and attach the paper.
- Run a long coding task, such as a refactor, a test suite or a migration, on a server that keeps going after you close your laptop.
- Use one hosted coding agent from your laptop, tablet or phone, picking up the same sessions everywhere.
- Try DeepCode with Claude, GPT, DeepSeek, Gemini, OpenRouter or a local-model gateway without installing Python 3.12 locally.

## Dependencies for DeepCode Hosting

- An API key from any model provider DeepCode supports (Anthropic, OpenAI, OpenRouter, DeepSeek, Gemini and others). You add it inside DeepCode after deploying, so the deploy itself asks no questions.
- Nothing else: one service, one volume.

### Deployment Dependencies

- DeepCode: https://github.com/HKUDS/DeepCode (PyPI package `deepcode-hku` 2.5.0)
- Template source: https://github.com/jaswantjat/deepcode-railway
- Caddy (gateway), ttyd and tmux (browser terminal)

## Get Started in 5 Steps

1. Click **Deploy** and wait for the DeepCode service to turn **Active**. It takes a few minutes the first time.
2. In Railway, open the **DeepCode** service, go to **Variables**, and copy the value of `DEEPCODE_ACCESS_URL`.
3. Open that link. DeepCode Web appears already signed in, with **Local agent ready** at the bottom left.
4. Go to **Settings** and add your model provider and API key, then use **Test** to check streaming.
5. Click **Open project folder**, choose `/data/projects` (or create a folder inside it), and start a session. Type `/paper` for Paper2Code.

After that, just open your service's public URL. This browser is remembered for 30 days. On a new device, open the access link again, or click **Sign in with password**.

## Variables

| Variable | Set by the template | What it does |
| --- | --- | --- |
| `DEEPCODE_ACCESS_URL` | Built from your domain | Your one-click private link. Keep it private. |
| `DEEPCODE_ACCESS_TOKEN` | Generated | The secret part of that link |
| `DEEPCODE_PASSWORD` | Generated | Password for the backup sign-in (username `deepcode`) |
| `DEEPCODE_TERMINAL` | Not set (on) | Set to `off` to remove the browser terminal |

To sign out every device, change `DEEPCODE_ACCESS_TOKEN` or `DEEPCODE_PASSWORD` and redeploy.

## Security

- Nothing is reachable without the access link or the password, except a health check at `/healthz`.
- DeepCode's internal management endpoints are never exposed. Its web API is protected by DeepCode's own one-time sign-in tickets and sessions.
- DeepCode's Linux sandbox (bubblewrap) is not available in Railway's unprivileged containers, so agent commands run directly in this container. Treat the access link like a password and share it only with people you trust.

## What Was Tested

A fresh deploy from this template was checked in a real browser: the access link signs you in with no prompt, the page reloads cleanly, a new tab and a service restart keep you signed in, the password sign-in works, a wrong link and strangers are turned away, and the terminal opens a persistent shell. Idle memory use is about 90 to 100 MB. Running a real coding task depends on your own model key, so that part was not tested.

## Why Deploy DeepCode (HKUDS) on Railway?

Railway is a singular platform to deploy your infrastructure stack. Railway will host your infrastructure so you don't have to deal with configuration, while allowing you to vertically and horizontally scale it.

By deploying DeepCode on Railway, you are one step closer to supporting a complete full-stack application with minimal burden. Host your servers, databases, AI agents, and more on Railway. New to Railway? [Sign up with this link](https://railway.com?referralCode=DEvaZv).

---

Community template. Not affiliated with or endorsed by HKUDS or the DeepCode authors. DeepCode is released under its own license; see the upstream repository.
