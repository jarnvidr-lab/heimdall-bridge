# Heimdall Memory Bridge

**Version:** 1.1.0  
**Updated:** 2025-10-18

## 1) What it is
A tiny FastAPI service that acts as an **authenticated façade** in front of your MCP Sandbox (or any compatible API) to provide:
- `/note`, `/batch` → append notes into persistent memory
- `/notes` → read back the stored memory
- `/timeline` (GET/POST) → simple timestamped event log
- `/health` → quick status proxy

It’s designed for **homelab use**: local, fast, and easy to deploy.

## 2) What it isn’t
- Not a database replacement. It stores simple JSON and forwards to your MCP.
- Not an internet-facing product. Keep it LAN-only unless you add stronger auth.
- Not tied to one backend. It talks to whatever MCP base URL you provide.

## 3) What you need
- Python 3.10+ on Linux (tested on Fedora/RHEL family)
- `pip` and `venv`
- A running MCP-compatible server (e.g., your FastAPI sandbox) with endpoints similar to:
  - `GET /health`
  - `GET /memory/read`
  - `POST /memory/write`
- If MCP is behind TLS with a private CA, install your CA into the system bundle and set `VERIFY` accordingly (recommended: `/etc/pki/tls/certs/ca-bundle.crt`).

## 4) Install

```bash
sudo install -d -m 0755 /srv/heimdall-bridge/app /srv/heimdall-bridge/scripts
sudo cp -r app scripts systemd .env.sample .gitignore README.md /srv/heimdall-bridge/

cd /srv/heimdall-bridge
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install fastapi uvicorn[standard] requests
deactivate

sudo cp /srv/heimdall-bridge/.env.sample /etc/sysconfig/heimdall-bridge.env
sudo nano /etc/sysconfig/heimdall-bridge.env

sudo cp systemd/heimdall-bridge.service /etc/systemd/system/
sudo cp systemd/heimdall-bridge-heartbeat.service /etc/systemd/system/
sudo cp systemd/heimdall-bridge-heartbeat.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now heimdall-bridge.service
sudo systemctl enable --now heimdall-bridge-heartbeat.timer
```

## 5) Usage examples

**Health**
```bash
curl -sS -H "Authorization: Bearer $API_TOKEN" http://127.0.0.1:9091/health | jq .
```

**Append a note**
```bash
curl -sS -X POST http://127.0.0.1:9091/note   -H "Authorization: Bearer $API_TOKEN"   -H "Content-Type: application/json"   -d '{"text":"deploy: build 42 OK"}' | jq .
```

**Append multiple notes**
```bash
curl -sS -X POST http://127.0.0.1:9091/batch   -H "Authorization: Bearer $API_TOKEN"   -H "Content-Type: application/json"   -d '{"notes":["forge: queued job 5","market: sold board"],"updated_by":"heimdall"}' | jq .
```

**Read memory**
```bash
curl -sS -H "Authorization: Bearer $API_TOKEN" http://127.0.0.1:9091/notes | jq .
```

**Timeline add + read**
```bash
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)
curl -sS -X POST http://127.0.0.1:9091/timeline   -H "Authorization: Bearer $API_TOKEN"   -H "Content-Type: application/json"   -d "{"note":"manual heartbeat","by":"cli","ts":"$TS"}" | jq .

curl -sS -H "Authorization: Bearer $API_TOKEN" http://127.0.0.1:9091/timeline | jq .
```

## 6) Optional: publish over HTTPS via Apache
If you already have Apache with TLS on your homelab, you can reverse proxy the bridge:

```
<Location /bridge/>
  ProxyPass        http://127.0.0.1:9091/
  ProxyPassReverse http://127.0.0.1:9091/
  RequestHeader set X-Forwarded-Proto "https"
  RequestHeader set X-Forwarded-Port  "443"
</Location>
```
Then test:
```bash
curl -ks -H "Authorization: Bearer $API_TOKEN" https://your-host/bridge/health | jq .
```

## 7) Security tips
- Keep the bridge bound to `127.0.0.1` and publish only via your TLS reverse proxy.
- Rotate `API_TOKEN` periodically.
- Treat `timeline.json` and MCP memory as sensitive; back up securely.

---

MIT License
