import os, json, threading
from typing import Dict, List, Optional
from fastapi import FastAPI, HTTPException, Header, Depends
from pydantic import BaseModel
import requests
from datetime import datetime, timezone
from pathlib import Path

MCP_BASE = os.environ.get("MCP_BASE", "https://your-mcp-host/mcp").rstrip("/")
UPDATED_BY = os.environ.get("UPDATED_BY", "heimdall-bridge")
VERIFY_ENV = os.environ.get("VERIFY", "true").lower()
VERIFY: Optional[bool|str]
if VERIFY_ENV in ("1","true","yes"):
    VERIFY = True
elif VERIFY_ENV in ("0","false","no"):
    VERIFY = False
else:
    VERIFY = VERIFY_ENV if VERIFY_ENV else True
LISTEN = os.environ.get("LISTEN", "127.0.0.1")
PORT = int(os.environ.get("PORT", "9091"))
API_TOKEN = os.environ.get("API_TOKEN", "").strip()
TIMELINE_PATH = Path(os.environ.get("TIMELINE_PATH", "/srv/heimdall-bridge/logs/timeline.json"))

TIMELINE_PATH.parent.mkdir(parents=True, exist_ok=True)
if not TIMELINE_PATH.exists():
    TIMELINE_PATH.write_text(json.dumps({"timeline": []}, indent=2))

app = FastAPI(title="Heimdall Memory Bridge", version="1.1.0")

class NoteIn(BaseModel):
    text: str

class BatchIn(BaseModel):
    notes: List[str]
    updated_by: Optional[str] = None

class TimelineIn(BaseModel):
    note: str
    by: Optional[str] = None
    ts: Optional[str] = None

def require_token(authorization: Optional[str] = Header(None)):
    if not API_TOKEN:
        return
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")
    token = authorization.removeprefix("Bearer ").strip()
    if token != API_TOKEN:
        raise HTTPException(status_code=403, detail="Bad token")

def mcp_get(path: str) -> Dict:
    r = requests.get(f"{MCP_BASE}{path}", verify=VERIFY, timeout=10)
    r.raise_for_status()
    return r.json()

def mcp_post(path: str, payload: Dict) -> Dict:
    r = requests.post(f"{MCP_BASE}{path}", json=payload, verify=VERIFY, timeout=10)
    r.raise_for_status()
    return r.json()

_timeline_lock = threading.Lock()
def timeline_append(entry: Dict) -> Dict:
    with _timeline_lock:
        data = json.loads(TIMELINE_PATH.read_text())
        if "timeline" not in data or not isinstance(data["timeline"], list):
            data["timeline"] = []
        data["timeline"].append(entry)
        TIMELINE_PATH.write_text(json.dumps(data, indent=2))
        return entry

@app.get("/health")
def health(dep: None = Depends(require_token)) -> Dict:
    try:
        h = mcp_get("/health")
        return {"status": "ok", "mcp": h}
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"MCP health failed: {e}")

@app.get("/notes")
def notes(dep: None = Depends(require_token)) -> Dict:
    try:
        return mcp_get("/memory/read")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"MCP read failed: {e}")

@app.post("/note")
def note(n: NoteIn, dep: None = Depends(require_token)) -> Dict:
    try:
        payload = {"notes": [n.text], "updated_by": UPDATED_BY}
        return mcp_post("/memory/write", payload)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"MCP write failed: {e}")

@app.post("/batch")
def batch(b: BatchIn, dep: None = Depends(require_token)) -> Dict:
    try:
        payload = {"notes": b.notes, "updated_by": b.updated_by or UPDATED_BY}
        return mcp_post("/memory/write", payload)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"MCP write failed: {e}")

@app.get("/timeline")
def get_timeline(dep: None = Depends(require_token)) -> Dict:
    try:
        data = json.loads(TIMELINE_PATH.read_text())
        return {"timeline": data.get("timeline", [])}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Timeline read failed: {e}")

@app.post("/timeline")
def post_timeline(t: TimelineIn, dep: None = Depends(require_token)) -> Dict:
    try:
        ts = t.ts or datetime.now(timezone.utc).isoformat()
        entry = {"ts": ts, "note": t.note, "by": t.by or UPDATED_BY}
        timeline_append(entry)
        return {"status": "ok", "entry": entry, "path": str(TIMELINE_PATH)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Timeline write failed: {e}")
