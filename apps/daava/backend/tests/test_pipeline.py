"""DAAVA-056/057/060/061: pipeline + Kapso webhook app, offline (FakeSIE).

The offline fake is not a language model, so these tests cover the cases decided
by exact aliases and rules (1, 4, 5), the clarification loop with a forced tie,
and every Kapso/guard/approval safety property. The SIE-dependent cases (2, 3)
are asserted against the real local models in tests/live/test_pipeline_live.py.
"""
import datetime as dt
import hashlib
import hmac
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from kit.mocks import fake_kapso_event

from apps.daava.backend.api.app import build_app
from apps.daava.backend.engine.pipeline import Daava
from apps.daava.backend.ingestion.world import load_world
from apps.daava.backend.messaging import guard
from apps.daava.backend.messaging.outbox import DryRunOutbox, LiveSendDisabled, live_send
from apps.daava.backend.models.message import GuardLabel, OutboundStatus
from apps.daava.backend.models.money import Money
from apps.daava.backend.sie.client import FakeSIE

DATA = Path(__file__).resolve().parents[2] / "data"
SECRET = "test-webhook-secret-not-real"
NOW = dt.datetime(2026, 12, 2, 5, 0, tzinfo=dt.timezone.utc)
CASE1 = ("Namaste bhaiya, Sharma Kirana se. November mein crunchy bites bada pack 60 peti liya tha, "
         "winter scheme ka claim bana do.")
CASE4 = "Please file the Kurkuri winter scheme claim for 50 cases of Crunchy Bites 75g, invoice attached."


class Media:
    def fetch(self, url):
        return (DATA / "invoices" / url.rsplit("/", 1)[-1]).read_bytes()


@pytest.fixture
def daava():
    return Daava(load_world(DATA), FakeSIE(), outbox=DryRunOutbox(), media=Media())


@pytest.fixture
def client(daava):
    return TestClient(build_app(daava, SECRET, clock=lambda: NOW))


def post(client, body, key="k1", secret=SECRET):
    raw = json.dumps(body, ensure_ascii=False).encode()
    sig = hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    return client.post("/webhooks/kapso", content=raw,
                       headers={"X-Webhook-Signature": sig, "X-Idempotency-Key": key})


def pdf_event(phone="919800000104", url="mock://media/NTL-26-27-1290.pdf"):
    msg = {"id": "wamid.T4", "from": phone, "type": "document",
           "kapso": {"content": CASE4, "media_data": {"content_type": "application/pdf",
                                                      "filename": "NTL-26-27-1290.pdf", "url": url}}}
    return {"type": "whatsapp.message.received", "data": {"message": msg, "conversation": {"id": "c4"}}}


def test_case1_text_to_pending_approval(client, daava):
    res = post(client, fake_kapso_event(CASE1, sender="919800000101")).json()["results"][0]
    assert res["status"] == "PENDING_APPROVAL" and res["reply_status"] == "SENT"
    assert "₹1,200.00" in res["reply"] and "60 peti" in res["reply"]
    d = client.get(f"/claims/{res['claim_id']}").json()
    assert d["amount"] == "1200.00" and d["party"]["matched_by"] == "sender phone"
    assert d["sku"]["match"]["reason"].startswith("exact alias")
    assert d["invoice_lines"] == ["NTL/26/27/1142#1"]
    # No invoice cited → R-103 checked nothing (credits/earlier claims are netted in R-105); every
    # other rule cites the document it relied on.
    r103 = next(r for r in d["rules"] if r["code"] == "R-103_PASS")
    assert r103["params"]["checked"] == [] and not r103["evidence"]
    assert all(r["evidence"] for r in d["rules"] if r is not r103)



def test_approval_notice_goes_to_sender_in_their_language(client, daava):
    res = post(client, fake_kapso_event(CASE1, sender="919800000101")).json()["results"][0]
    r = client.post(f"/claims/{res['claim_id']}/approve", json={"approver_id": "acc-1", "approval_id": "APR-7"}).json()
    note = daava.outbox.sent[-1]
    assert r["status"] == "APPROVED" and note.approval_id == "APR-7"
    assert note.language.value == "hi-Latn" and "approve ho gaya" in note.text
    assert note.to.phone == "919800000101"

def test_case4_pdf_attachment_holds_with_circular_quote(client):
    res = post(client, pdf_event()).json()["results"][0]
    assert res["status"] == "ON_HOLD" and "30 Nov 2026" in res["reply"]
    d = client.get(f"/claims/{res['claim_id']}").json()
    assert (d["amount"], d["held_amount"]) == ("0", "1000.00")
    assert [r["code"] for r in d["rules"] if r["outcome"] != "PASS"] == ["R-101_DATE_EXPIRED"]
    assert any(e["doc"].endswith(".pdf") and "NTL/26-27/1290" in e["quote"] for e in d["evidence"])


def test_case5_money_waits_for_a_named_person(client, daava):
    d = client.post("/runs/distributor", json={"party_id": "R-05", "sku": "KF-CB-200"}).json()
    assert (d["status"], d["amount"], d["approval_level"]) == ("PENDING_APPROVAL", "45000.00", "SENIOR")
    assert len(d["invoice_lines"]) == 12 and not daava.outbox.sent
    r = client.post(f"/claims/{d['claim_id']}/approve", json={"approver_id": "sr-1", "approval_id": "APR-9"}).json()
    assert r["status"] == "APPROVED" and r["reply_status"] == "SENT" and "₹45,000.00" in r["reply"]
    assert daava.outbox.sent[-1].commits_money and daava.outbox.sent[-1].approval_id == "APR-9"


def test_case3_clarification_loop_with_forced_tie(daava, client, monkeypatch):
    from apps.daava.backend.matching import matcher

    real = matcher.decide

    def tie(index, text, policy=None, **kw):
        d = real(index, text, policy or matcher.Policy(), **kw)
        if index is daava.sku_index and "restrict_to" not in kw and "wala claim" in text:
            return matcher.Decision(matcher.Outcome.AMBIGUOUS, None, d.candidates, "forced tie",
                                    options=["KF-CB-200", "KF-CB-075"])
        return d

    monkeypatch.setattr("apps.daava.backend.engine.pipeline.decide", tie)
    first = post(client, fake_kapso_event("Verma ji ka crunchy bites wala claim daal do, 40 peti.",
                                          sender="919800000103"), key="a").json()["results"][0]
    assert first["status"] == "NEEDS_CLARIFICATION" and first["claim_id"] is None and "₹" not in first["reply"]
    again = post(client, fake_kapso_event("pata nahi", sender="919800000103"), key="b").json()["results"][0]
    assert again["status"] == "NEEDS_CLARIFICATION"
    done = post(client, fake_kapso_event("200 wala", sender="919800000103"), key="c").json()["results"][0]
    assert done["status"] == "PENDING_APPROVAL" and "₹600.00" in done["reply"]


def test_ledger_tiebreak_when_only_one_option_was_bought(daava):
    steps = []
    assert daava._ledger_tiebreak("R-01", ["KF-CB-200", "KF-CB-075"], steps) == "KF-CB-200"
    assert daava._ledger_tiebreak("R-03", ["KF-CB-200", "KF-CB-075"], steps) is None


# ---------------------------------------------------------------- Kapso receiver safety
def test_bad_signature_rejected(client):
    assert post(client, fake_kapso_event(CASE1), secret="wrong").status_code == 401


def test_empty_secret_refuses_traffic(daava):
    c = TestClient(build_app(daava, ""))
    assert post(c, fake_kapso_event(CASE1)).status_code == 503


def test_retry_with_same_idempotency_key_processed_once(client, daava):
    body = fake_kapso_event(CASE1, sender="919800000101")
    post(client, body, key="same")
    assert post(client, body, key="same").json()["duplicate"] is True
    assert len(daava.claims) == 1


def test_history_sync_never_starts_a_claim(client, daava):
    body = fake_kapso_event(CASE1, sender="919800000101")
    body["data"]["message"]["kapso"] = {"origin": "history_sync"}
    assert post(client, body).json()["results"][0]["status"] == "IGNORED" and not daava.claims


def test_expired_media_link_asks_to_resend(daava):
    from apps.daava.backend.models.message import InboundMessage
    from kit.mocks import parse_webhook

    (ev,) = parse_webhook(json.dumps(pdf_event()).encode())
    msg = InboundMessage.from_kapso(ev, received_at=NOW)
    late = msg.model_copy(update={"raw": msg.raw.model_copy(update={"media_url_expires_at": NOW})})
    r = daava.handle(late)
    assert r.status == "ASKED" and "again" in r.reply.text


def test_voice_without_transcript_asks_to_type(client):
    body = {"data": {"message": {"id": "wamid.V", "from": "919800000102", "type": "audio",
                                 "kapso": {"media_data": {"content_type": "audio/ogg", "url": "mock://a.ogg"}}}}}
    assert post(client, body).json()["results"][0]["status"] == "ASKED"


def test_unknown_sender_and_shop_asks(client):
    r = post(client, fake_kapso_event("crunchy bites bada pack 60 peti", sender="919811111111")).json()["results"][0]
    assert r["status"] == "ASKED"


# ---------------------------------------------------------------- guard + outbox
@pytest.mark.parametrize("text,ok", [
    ("Claim ₹1,200.00 for 60 peti sent for approval.", True),
    ("Claim ₹12,000.00 for 60 peti sent for approval.", False),
    ("Claim ₹1,200.00 for 70 peti.", False),
    ("Aapko ₹1,200.00 pakka mil jayega.", False),
    ("Call me on 9876543210.", False),
])
def test_guard(text, ok):
    v = guard.check(text, amounts={Money("1200")}, quantities={60}, now=NOW)
    assert (v.label is GuardLabel.SAFE) is ok


def test_unsafe_reply_is_held_not_sent(daava):
    from apps.daava.backend.models.message import Language, Sender

    out = daava._send(Sender(phone="919800000101"), Language.EN, "You will be paid ₹99.00 guaranteed",
                      amounts={Money("1200")}, quantities={60})
    assert out.status is OutboundStatus.BLOCKED and out in daava.outbox.held and out not in daava.outbox.sent


class FakeResp:
    def __init__(self, code, data):
        self.status_code, self._data, self.content = code, data, b"x"

    def json(self):
        return self._data


def _sent_msg(client, daava):
    post(client, fake_kapso_event(CASE1, sender="919800000101"))
    return daava.outbox.sent[-1]


LIVE = dict(base_url="https://api.kapso.ai", api_key="k-test", phone_number_id="597907523413541")


@pytest.mark.parametrize("enabled,allow", [(False, {"919800000101"}), (True, set()), (True, {"910000000000"})])
def test_live_send_gates_block(client, daava, enabled, allow):
    msg = _sent_msg(client, daava)
    with pytest.raises(LiveSendDisabled):
        live_send(msg, enabled=enabled, allowlist=allow, post=lambda *a, **k: pytest.fail("no network"), **LIVE)


def test_live_send_refuses_blocked_message(client, daava):
    msg = _sent_msg(client, daava)
    blocked = msg.model_copy(update={"status": OutboundStatus.BLOCKED})
    with pytest.raises(LiveSendDisabled):
        live_send(blocked, enabled=True, allowlist={"919800000101"}, post=lambda *a, **k: pytest.fail("x"), **LIVE)


def test_live_send_request_shape(client, daava):
    msg, calls = _sent_msg(client, daava), []

    def fake_post(url, json, headers, timeout):
        calls.append((url, json, headers))
        return FakeResp(200, {"messages": [{"id": "wamid.TEST"}]})

    r = live_send(msg, enabled=True, allowlist={"919800000101"}, post=fake_post, **LIVE)
    url, body, headers = calls[0]
    assert url == "https://api.kapso.ai/meta/whatsapp/v24.0/597907523413541/messages"
    assert body == {"messaging_product": "whatsapp", "to": "919800000101", "type": "text", "text": {"body": msg.text}}
    assert headers == {"X-API-Key": "k-test"} and r["wamid"] == "wamid.TEST"


def test_send_live_endpoint_off_by_default_and_once_only(daava):
    off = TestClient(build_app(daava, SECRET, clock=lambda: NOW))
    msg = _sent_msg(off, daava)
    assert off.post(f"/outbox/{msg.id}/send-live").status_code == 403
    sent = []
    on = TestClient(build_app(daava, SECRET, clock=lambda: NOW,
                              live_sender=lambda m: sent.append(m.id) or {"wamid": "wamid.X", "status_code": 200}))
    first, again = on.post(f"/outbox/{msg.id}/send-live").json(), on.post(f"/outbox/{msg.id}/send-live").json()
    assert first["wamid"] == "wamid.X" and again["already_sent"] is True and sent == [msg.id]
    assert on.post("/outbox/out-9999/send-live").status_code == 404


def test_send_live_record_survives_restart(daava, tmp_path):
    log, sent = tmp_path / "live_sent.json", []
    sender = lambda m: sent.append(m.id) or {"wamid": "wamid.Y", "status_code": 200}
    first = TestClient(build_app(daava, SECRET, clock=lambda: NOW, live_sender=sender, live_log=log))
    msg = _sent_msg(first, daava)
    first.post(f"/outbox/{msg.id}/send-live")
    again = TestClient(build_app(daava, SECRET, clock=lambda: NOW, live_sender=sender, live_log=log))
    assert again.post(f"/outbox/{msg.id}/send-live").json()["already_sent"] is True and sent == [msg.id]



def test_live_record_does_not_carry_over_to_a_reused_id(daava, tmp_path):
    log, sent = tmp_path / "live_sent.json", []
    sender = lambda m: sent.append(m.text) or {"wamid": "wamid.Z", "status_code": 200}
    c = TestClient(build_app(daava, SECRET, clock=lambda: NOW, live_sender=sender, live_log=log))
    msg = _sent_msg(c, daava)
    c.post(f"/outbox/{msg.id}/send-live")
    daava.outbox.sent[-1] = msg.model_copy(update={"text": msg.text + " (different message)"})
    c2 = TestClient(build_app(daava, SECRET, clock=lambda: NOW, live_sender=sender, live_log=log))
    assert c2.get("/outbox/live").json() == {}
    assert c2.post(f"/outbox/{msg.id}/send-live").json()["already_sent"] is False and len(sent) == 2
