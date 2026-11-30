"""Disposable SIE validation runner for research/iteration_2/superlinked/02_MODEL_VALIDATION.md.

NOT product code. Run only with an SIE key you are allowed to spend:
    uv run --with sie-sdk --with python-dotenv sie_validation.py X0 X3 X8
Reads data from ./data, writes one JSON line per call to ./results/<timestamp>.jsonl.
Call shapes copied from superlinked/cookbook recipes (personal/turn_messages_into_actions).
"""

from __future__ import annotations

import csv
import json
import os
import sys
import time
from pathlib import Path

from sie_sdk import SIEClient
from sie_sdk.types import Item

HERE = Path(__file__).parent
DATA = HERE / "data"
OUT = HERE / "results" / f"{time.strftime('%Y%m%d-%H%M%S')}.jsonl"
TYPES = {
    "order": "The sender orders goods or asks for a quantity to be supplied.",
    "promise_to_pay": "The sender promises to pay by a date or soon.",
    "dispute": "The sender disputes a price, quantity, quality or amount.",
    "price_talk": "The sender proposes or agrees a rate, discount or credit term.",
    "payment_claim": "The sender says a payment was already made.",
    "other": "Anything else, such as greetings or chit-chat.",
}


def client(remote: str | None = None) -> SIEClient:
    key = os.environ.get("SIE_API_KEY", "").strip()
    if not key:
        sys.exit("Set SIE_API_KEY first (and only if you are authorized to spend credits).")
    base = os.environ.get("SIE_BASE_URL", "https://api.superlinked.com")
    return SIEClient(base, api_key=key, timeout_s=900, remote=remote)  # type: ignore[arg-type]


def log(exp: str, model: str, inp: str, started: float, out: object, err: str | None) -> None:
    OUT.parent.mkdir(exist_ok=True)
    meta = out.get("request") if isinstance(out, dict) else None
    row = {"exp": exp, "model": model, "input": inp[:300], "ms": round((time.time() - started) * 1000),
           "served_by": meta, "output": out if err is None else None, "error": err}
    with OUT.open("a") as f:
        f.write(json.dumps(row, default=str, ensure_ascii=False) + "\n")


def call(exp: str, model: str, inp: str, fn):  # noqa: ANN001
    t = time.time()
    try:
        out = fn()
        log(exp, model, inp, t, out, None)
        return out
    except Exception as e:  # record every failure, never hide it
        log(exp, model, inp, t, None, f"{type(e).__name__}: {e}")
        return None


def lines() -> list[dict[str, str]]:
    with (DATA / "lines.csv").open() as f:
        return list(csv.DictReader(f))


def decide(c: SIEClient, exp: str, model: str, rows: list[dict[str, str]]) -> None:
    schema = {"type": {"type": "choice", "instructions": "What kind of trade message is this?",
                       "criteria": TYPES}}
    for r in rows:
        call(exp, model, r["text"], lambda r=r: c.extract(model, Item(text=r["text"]), output_schema=schema))


def x0() -> None:
    rows = lines()[:5]
    decide(client(), "X0-relay-allowed", "fastino/GLiNER2.5-Decide", rows)
    decide(client("forbid"), "X0-relay-forbid", "fastino/GLiNER2.5-Decide", rows)


def x1() -> None:
    c, m = client("forbid"), "openai/whisper-large-v3-turbo"
    for p in sorted((DATA / "voice").glob("*.*")):
        if p.suffix == ".csv":
            continue
        audio = {"data": p.read_bytes(), "format": p.suffix.lstrip(".").lower()}
        call("X1", m, p.name, lambda a=audio: c.extract(
            m, Item(audio=a), options={"timestamp_granularities": ["segment"]}))


def x3() -> None:
    decide(client("forbid"), "X3", "fastino/GLiNER2.5-Decide", lines())


def x4() -> None:
    c, m = client("forbid"), "fastino/gliner2-large-v1"
    fields = {
        "amount": "money amount in rupees as written, such as 2,450 or dhai hazaar",
        "date": "a date or relative day, such as kal or next Monday",
        "quantity": "number of units, boxes or peti",
        "party": "name of a shop, firm or person",
    }  # same JSON-schema shape as the cookbook's field_schema()
    schema = {"type": "object",
              "properties": {k: {"type": "string", "description": v} for k, v in fields.items()}}
    for r in lines():
        call("X4", m, r["text"], lambda r=r: c.extract(m, Item(text=r["text"]), output_schema=schema))


def x5() -> None:
    c = client("forbid")
    for m in ("lightonai/LightOnOCR-3-4B", "zai-org/GLM-OCR"):
        for p in sorted((DATA / "images").glob("*.[pj][np]g")):
            call("X5", m, p.name, lambda p=p, m=m: c.extract(m, Item(images=[p.read_bytes()])))


def x8() -> None:
    c = client("forbid")
    text = (DATA / "code_logs" / "logs.txt").read_text().splitlines()
    for m in ("superlinked/pii-redact", "urchade/gliner_multi_pii-v1"):
        for line in text:
            call("X8", m, line, lambda line=line, m=m: c.extract(m, Item(text=line)))


RUNS = {"X0": x0, "X1": x1, "X3": x3, "X4": x4, "X5": x5, "X8": x8}

if __name__ == "__main__":
    for name in sys.argv[1:] or ["X0"]:
        RUNS[name]()
    print(f"wrote {OUT}")
