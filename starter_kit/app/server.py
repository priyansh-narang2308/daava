"""Demo shell: run an agent, watch its trace. Also a Kapso-shaped webhook receiver.

    uv run uvicorn app.server:app --reload --port 8000     ->  http://127.0.0.1:8000

Swap AGENT_FACTORY for the Dec 5 agent; the UI needs no changes (it only renders traces).
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel

from examples.kb_agent import make_agent as AGENT_FACTORY
from kit import mocks
from kit.config import SETTINGS

app = FastAPI(title="Infer-a-Thon starter kit")
STATIC = Path(__file__).parent / "static"
_dedupe = mocks.Deduper()


class RunIn(BaseModel):
    task: str
    planner: str | None = None   # "claude" | "scripted"


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/config")
def config():
    return {"model": SETTINGS.model, "effort": SETTINGS.effort, "planner": SETTINGS.planner,
            "perception": SETTINGS.perception, "sie": "n/a" if SETTINGS.perception == "fake" else ("local" if SETTINGS.sie_local else "serverless")}


@app.post("/api/run")
def run(body: RunIn):
    tr = AGENT_FACTORY(body.planner).run(body.task)
    return tr.to_dict()


@app.get("/api/runs")
def runs(limit: int = 30):
    files = sorted(SETTINGS.runs_dir.glob("*.json"), reverse=True)[:limit] if SETTINGS.runs_dir.exists() else []
    out = []
    for f in files:
        d = json.loads(f.read_text())
        out.append({"id": d["id"], "task": d["task"][:120], "status": d["status"],
                    **{k: d["summary"][k] for k in ("ms", "usd")}})
    return out


@app.get("/api/runs/{run_id}")
def get_run(run_id: str):
    for f in SETTINGS.runs_dir.glob(f"*_{run_id}.json"):
        return json.loads(f.read_text())
    raise HTTPException(404)


@app.post("/webhooks/kapso")
async def kapso(request: Request, x_webhook_signature: str | None = Header(None),
                x_idempotency_key: str | None = Header(None)):
    raw = await request.body()
    secret = os.environ.get("KAPSO_WEBHOOK_SECRET", "")
    if not secret or not mocks.verify_signature(raw, x_webhook_signature, secret):
        raise HTTPException(401, "bad signature")
    if not _dedupe.first_time(x_idempotency_key):
        return {"status": "duplicate"}            # 200 so Kapso stops retrying
    results = []
    for ev in mocks.parse_webhook(raw):
        if ev["history"] or not ev["text"]:
            results.append({"message_id": ev["message_id"], "skipped": "history or empty"})
            continue
        tr = AGENT_FACTORY().run(ev["text"])
        results.append({"message_id": ev["message_id"], "trace": tr.id, "reply": tr.final})
    return {"status": "ok", "results": results}   # sending replies via Kapso is left out on purpose (sandbox only)
