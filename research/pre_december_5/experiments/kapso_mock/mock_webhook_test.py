"""Local mock of Kapso -> our webhook. No Kapso account, no WhatsApp number, no network beyond 127.0.0.1.

What this verifies (by execution): OUR receiver logic for the documented contract:
  HMAC-SHA256 of the raw body in X-Webhook-Signature (hex, timing-safe compare),
  dedupe on X-Idempotency-Key, X-Webhook-Event routing, X-Webhook-Batch / {"batch":true,"data":[...]},
  text / audio(kapso.transcript) / image(media_data) / history_sync origin, fast 200 + async processing,
  and retry behaviour (non-200 -> sender retries immediately, +10 s, +40 s; simulated with 0 s waits).
What it does NOT verify: that real Kapso sends exactly these bytes. Payloads are copied from
docs.kapso.ai/docs/platform/webhooks/{message-events,advanced,security}.md (read 2026-11-17).
Run: python3 mock_webhook_test.py   -> writes ../results/kapso_mock_results.json
"""
import hashlib, hmac, json, queue, threading, time, uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

SECRET = "test-secret-not-real"
SEEN, PROCESSED, Q = set(), [], queue.Queue()
FAIL_NEXT = {"n": 0}  # make the receiver fail N times to exercise sender retries


def verify(raw: bytes, sig: str | None) -> bool:
    if not isinstance(sig, str):
        return False
    exp = hmac.new(SECRET.encode(), raw, hashlib.sha256).hexdigest()
    return hmac.compare_digest(exp, sig)


def normalise(item: dict) -> dict:
    m = item.get("message", {}); k = m.get("kapso", {})
    return {"id": m.get("id"), "type": m.get("type"), "origin": k.get("origin"),
            "text": (m.get("text") or {}).get("body") or (k.get("transcript") or {}).get("text") or k.get("content"),
            "has_media": k.get("has_media", False), "media": (k.get("media_data") or {}).get("content_type"),
            "from_history": k.get("origin") == "history_sync",
            "conversation": (item.get("conversation") or {}).get("id")}


def worker():
    while True:
        ev, body = Q.get()
        items = body["data"] if body.get("batch") else [body]
        for it in items:
            PROCESSED.append({"event": ev, **normalise(it)})
        Q.task_done()


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if not verify(raw, self.headers.get("X-Webhook-Signature")):
            return self._r(401, "bad signature")
        key = self.headers.get("X-Idempotency-Key")
        if key in SEEN:
            return self._r(200, "duplicate")
        if FAIL_NEXT["n"] > 0:
            FAIL_NEXT["n"] -= 1
            return self._r(500, "simulated failure")
        try:
            body = json.loads(raw)
        except ValueError:
            return self._r(400, "bad json")
        SEEN.add(key)
        Q.put((self.headers.get("X-Webhook-Event"), body))  # ack fast, process async
        return self._r(200, "ok")

    def _r(self, code, msg):
        self.send_response(code); self.end_headers(); self.wfile.write(msg.encode())


def send(port, body, event="whatsapp.message.received", key=None, secret=SECRET, batch=False, tamper=False):
    raw = json.dumps(body).encode()
    sig = hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    if tamper:
        raw = raw.replace(b"54", b"99", 1)
    hdr = {"Content-Type": "application/json", "X-Webhook-Signature": sig, "X-Webhook-Event": event,
           "X-Idempotency-Key": key or str(uuid.uuid4())}
    if batch:
        hdr["X-Webhook-Batch"] = "true"
    attempts = []
    for wait in (0, 10, 40):  # documented schedule; we do not actually sleep
        try:
            with urlopen(Request(f"http://127.0.0.1:{port}/", raw, hdr), timeout=5) as r:
                attempts.append(r.status); return attempts, r.read().decode()
        except HTTPError as e:
            attempts.append(e.code)
            if e.code in (400, 401):
                return attempts, e.read().decode()
    return attempts, "gave up after 3 attempts"


def msg(mid, text=None, mtype="text", origin="cloud_api", **kapso):
    m = {"id": mid, "timestamp": "1763550000", "type": mtype, "kapso": {"direction": "inbound", "status": "received", "origin": origin, **kapso}}
    if text is not None:
        m["text"] = {"body": text}
    return {"message": m, "conversation": {"id": "conv_test", "phone_number_id": "000000000000000"}, "phone_number_id": "000000000000000"}


def main():
    srv = HTTPServer(("127.0.0.1", 0), H); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    threading.Thread(target=worker, daemon=True).start()
    cases = []

    def case(name, expect, *a, **kw):
        t0 = time.perf_counter(); att, resp = send(port, *a, **kw)
        cases.append({"case": name, "attempts": att, "response": resp, "ms": round((time.perf_counter() - t0) * 1000, 1),
                      "expected": expect, "ok": (att[-1] == expect[0] and resp == expect[1])})

    case("valid text", (200, "ok"), msg("wamid.t1", "Payment next Monday tak kar denge, 54 hazaar wala bill"))
    case("tampered body", (401, "bad signature"), msg("wamid.t2", "pay 54000"), tamper=True)
    case("wrong secret", (401, "bad signature"), msg("wamid.t3", "hi"), secret="other")
    case("duplicate idempotency key (1st)", (200, "ok"), msg("wamid.t4", "dup test"), key="idem-1")
    case("duplicate idempotency key (2nd)", (200, "duplicate"), msg("wamid.t4", "dup test"), key="idem-1")
    case("audio with kapso transcript", (200, "ok"), msg("wamid.a1", None, "audio", has_media=True,
         transcript={"text": "Bhaiya dhai lakh ka cheque 15 tarikh ko"}, media_data={"content_type": "audio/ogg", "filename": "voice.ogg"}))
    case("image statement", (200, "ok"), msg("wamid.i1", None, "image", has_media=True,
         media_data={"content_type": "image/jpeg", "filename": "statement.jpg", "url": "https://example.invalid/media"}))
    case("history_sync origin", (200, "ok"), msg("wamid.h1", "purana message", origin="history_sync"))
    case("batched envelope", (200, "ok"), {"type": "whatsapp.message.received", "batch": True,
         "data": [msg("wamid.b1", "First"), msg("wamid.b2", "Second")]}, batch=True)
    FAIL_NEXT["n"] = 2
    case("receiver fails twice then recovers (retry path)", (200, "ok"), msg("wamid.r1", "retry me"))
    FAIL_NEXT["n"] = 3
    case("receiver fails 3 times (event lost)", (500, "gave up after 3 attempts"), msg("wamid.r2", "lost"))
    Q.join(); srv.shutdown()
    out = {"cases": cases, "passed": sum(c["ok"] for c in cases), "total": len(cases), "processed": PROCESSED,
           "scope": "local receiver logic vs documented contract; NOT an end-to-end Kapso test"}
    res = Path(__file__).resolve().parent.parent / "results" / "kapso_mock_results.json"
    res.write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(f"{out['passed']}/{out['total']} cases as expected; {len(PROCESSED)} messages processed")
    for c in cases:
        print(("OK  " if c["ok"] else "BAD ") + c["case"], c["attempts"], c["response"])


if __name__ == "__main__":
    main()
