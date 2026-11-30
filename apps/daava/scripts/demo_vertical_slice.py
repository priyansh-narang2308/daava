"""Run the five demo cases end to end: signed Kapso webhooks → SIE → rules → guarded replies.

    ./start_sie_local.sh                                   (repo root, once)
    cd apps/daava && uv run python scripts/demo_vertical_slice.py          # live local SIE
    cd apps/daava && uv run python scripts/demo_vertical_slice.py --fake   # offline stand-in (not model quality)

Everything is fictional. Nothing is sent to WhatsApp: replies land in the dry-run
outbox. Writes evals/results/vertical_slice_<timestamp>.json.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import hmac
import json
import sys
import time
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(APP.parents[1]), str(APP.parents[1] / "starter_kit")]

from fastapi.testclient import TestClient  # noqa: E402

from kit.mocks import fake_kapso_event  # noqa: E402

from apps.daava.backend.api.app import build_app  # noqa: E402
from apps.daava.backend.engine.pipeline import Daava  # noqa: E402
from apps.daava.backend.ingestion.world import load_world  # noqa: E402
from apps.daava.backend.messaging.outbox import DryRunOutbox  # noqa: E402

SECRET = "demo-webhook-secret-not-real"
NOW = dt.datetime(2026, 12, 2, 5, 0, tzinfo=dt.timezone.utc)   # 10:30 IST, fixed for reproducibility
CASES = [
    ("1 Hinglish text", "919800000101", "text",
     "Namaste bhaiya, Sharma Kirana se. November mein crunchy bites bada pack 60 peti liya tha, "
     "winter scheme ka claim bana do."),
    ("2 Hindi voice (Kapso transcript)", "919800000102", "voice",
     "गुप्ता जी की दुकान से बोल रहे हैं। बड़े वाले क्रंची बाइट्स की पैंतीस पेटी का स्कीम क्लेम डाल दीजिए।"),
    ("3 Hinglish, unclear", "919800000103", "text", "Verma ji ka crunchy bites wala claim daal do, 40 peti."),
    ("3 follow-up answer", "919800000103", "text", "200 wala"),
    ("4 English + invoice PDF", "919800000104", "pdf",
     "Please file the Kurkuri winter scheme claim for 50 cases of Crunchy Bites 75g, invoice attached."),
]


class FixtureMedia:
    """Stands in for Kapso's 5-minute media URL (DAAVA-062 does real downloads)."""

    def fetch(self, url: str) -> bytes:
        name = url.rsplit("/", 1)[-1]
        return (APP / "data" / "invoices" / name).read_bytes()


def body_for(i: int, phone: str, kind: str, text: str) -> dict:
    msg_id = f"wamid.DEMO{i:03d}"
    if kind == "pdf":
        msg = {"id": msg_id, "from": phone, "type": "document",
               "kapso": {"has_media": True, "content": text,
                         "media_data": {"content_type": "application/pdf", "filename": "NTL-26-27-1290.pdf",
                                        "url": "mock://media/NTL-26-27-1290.pdf"}}}
        return {"type": "whatsapp.message.received",
                "data": {"message": msg, "conversation": {"id": f"conv-{phone[-3:]}"}}}
    ev = fake_kapso_event(text, sender=phone, msg_id=msg_id, transcript=(kind == "voice"))
    ev["data"]["conversation"]["id"] = f"conv-{phone[-3:]}"
    return ev


def post(client: TestClient, body: dict, key: str) -> dict:
    raw = json.dumps(body, ensure_ascii=False).encode()
    sig = hmac.new(SECRET.encode(), raw, hashlib.sha256).hexdigest()
    r = client.post("/webhooks/kapso", content=raw, headers={
        "X-Webhook-Signature": sig, "X-Idempotency-Key": key, "Content-Type": "application/json"})
    r.raise_for_status()
    return r.json()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fake", action="store_true", help="offline FakeSIE (not model quality)")
    args = ap.parse_args(argv)
    if args.fake:
        from apps.daava.backend.sie.client import FakeSIE
        sie = FakeSIE()
    else:
        from apps.daava.backend.sie.client import SIE
        sie = SIE()

    world = load_world(APP / "data")
    t0 = time.perf_counter()
    daava = Daava(world, sie, outbox=DryRunOutbox(), media=FixtureMedia())
    client = TestClient(build_app(daava, SECRET, clock=lambda: NOW))
    rows = []
    for i, (label, phone, kind, text) in enumerate(CASES, 1):
        t = time.perf_counter()
        res = post(client, body_for(i, phone, kind, text), key=f"idem-{i}")["results"][0]
        res["ms"] = round((time.perf_counter() - t) * 1000)
        rows.append({"case": label, **res})
    dup = post(client, body_for(1, *CASES[0][1:]), key="idem-1")  # Kapso retry: must be deduplicated
    t = time.perf_counter()
    run = client.post("/runs/distributor", json={"party_id": "R-05", "sku": "KF-CB-200"}).json()
    rows.append({"case": "5 ERP ledger run", "status": run["status"], "claim_id": run["claim_id"],
                 "reply": "(held until approval)", "reply_status": None, "ms": round((time.perf_counter() - t) * 1000)})
    appr = client.post(f"/claims/{run['claim_id']}/approve",
                       json={"approver_id": "senior-approver-1", "approval_id": "APR-0001"}).json()
    rows.append({"case": "5 after senior approval", "status": appr["status"], "claim_id": run["claim_id"],
                 "reply": appr["reply"], "reply_status": appr["reply_status"], "ms": None})

    dossiers = {c["id"]: client.get(f"/claims/{c['id']}").json() for c in client.get("/claims").json()}
    for r in rows:
        d = dossiers.get(r.get("claim_id") or "", {})
        r["amount"], r["held"], r["approval_level"] = d.get("amount"), d.get("held_amount"), d.get("approval_level")
        print(f"\n[{r['case']}] {r['status']}  amount={r['amount']} held={r['held']} level={r['approval_level']} "
              f"({r['ms']} ms)\n  reply ({r['reply_status']}): {r['reply']}")
    print(f"\nKapso retry deduplicated: {dup['duplicate']}")
    calls = [{"job": c.job, "model": c.model, "served_by": c.served_by, "ms": c.ms, "items": c.n_items}
             for c in sie.calls]
    by_model: dict[str, list[float]] = {}
    for c in calls:
        by_model.setdefault(c["model"], []).append(c["ms"])
    print("\nSIE calls:", {m: {"calls": len(v), "max_ms": max(v)} for m, v in by_model.items()})
    out = APP / "evals" / "results" / f"vertical_slice_{dt.datetime.now():%Y%m%d_%H%M%S}{'_fake' if args.fake else ''}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "note": "5 fictional demo cases; a smoke run of the pipeline, not an accuracy measurement",
        "backend": "fake" if args.fake else "local SIE 127.0.0.1:8090", "index_build_ms": daava.index_ms,
        "total_s": round(time.perf_counter() - t0, 1), "cases": rows, "kapso_retry_deduplicated": dup["duplicate"],
        "dossiers": dossiers, "outbox": client.get("/outbox").json(), "sie_calls": calls,
    }, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(f"\nwrote {out.relative_to(APP)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
