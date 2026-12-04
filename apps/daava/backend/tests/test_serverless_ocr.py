"""SIE Serverless photo OCR: budget cap, Markdown cleanup, failure fallback (offline, fake client)."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from apps.daava.backend.engine.pipeline import Daava
from apps.daava.backend.ingestion.image import OcrUnavailableError
from apps.daava.backend.ingestion.world import load_world
from apps.daava.backend.sie.client import FakeSIE
from apps.daava.backend.sie.serverless_ocr import ServerlessOCR

DATA = Path(__file__).resolve().parents[2] / "data"
CHIT = (DATA / "images" / "chit_verma_crunchy.jpg").read_bytes()


class FakeClient:
    def __init__(self, text="*Verma Provision Store*\n\n**40 peti**", credits=12, fail=False):
        self.text, self.credits, self.fail, self.seen = text, credits, fail, []

    def extract(self, model, item):
        self.seen.append((model, item))
        if self.fail:
            raise TimeoutError("cold start")
        return {"entities": [{"text": self.text}], "request": {"credits_debited": self.credits}}


@pytest.mark.parametrize("budget", [0, -1, 5.01, 20])
def test_budget_must_be_positive_and_at_most_five_dollars(budget):
    with pytest.raises(ValueError):
        ServerlessOCR(api_key="k", budget_usd=budget, client=FakeClient())


def test_needs_an_api_key():
    with pytest.raises(ValueError):
        ServerlessOCR(api_key="", budget_usd=1, client=FakeClient())


def test_reads_text_strips_markdown_and_meters_credits():
    ocr = ServerlessOCR(api_key="k", budget_usd=1, client=FakeClient())
    res = ocr(CHIT)
    assert res.text == "Verma Provision Store\n\n40 peti"
    assert res.quantities == (40,)
    assert res.engine == "sie-serverless:lightonai/LightOnOCR-3-4B"
    assert ocr.spent_credits == 12 and ocr.spent_usd == pytest.approx(0.00012)
    assert ocr.calls[-1]["ok"] is True


def test_refuses_once_the_budget_is_used_up():
    client = FakeClient(credits=100_000)  # $1.00 per call
    ocr = ServerlessOCR(api_key="k", budget_usd=1, client=client)
    ocr(CHIT)
    with pytest.raises(OcrUnavailableError, match="budget"):
        ocr(CHIT)
    assert len(client.seen) == 1  # the second call never reached SIE


def test_client_failure_becomes_ocr_unavailable():
    ocr = ServerlessOCR(api_key="k", budget_usd=1, client=FakeClient(fail=True))
    with pytest.raises(OcrUnavailableError):
        ocr(CHIT)
    assert ocr.calls[-1]["ok"] is False and ocr.spent_credits == 0


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="local tesseract not installed")
def test_pipeline_falls_back_to_tesseract_when_sie_ocr_fails():
    daava = Daava(load_world(DATA), FakeSIE(), ocr=ServerlessOCR(api_key="k", budget_usd=1, client=FakeClient(fail=True)))
    steps: list[dict] = []
    res = daava._read_photo(CHIT, steps)
    assert res.engine == "tesseract-local"
    assert steps and steps[0]["step"] == "image_ocr_fallback"
    assert "40 peti" in res.text


# ---------------------------------------------------------------- Qwen3Guard stage + shared spend meter
import datetime as dt  # noqa: E402

from apps.daava.backend.messaging import guard  # noqa: E402
from apps.daava.backend.models.message import GuardLabel  # noqa: E402
from apps.daava.backend.models.money import Money  # noqa: E402
from apps.daava.backend.sie.serverless_guard import ServerlessGuard  # noqa: E402
from apps.daava.backend.sie.spend import SpendMeter  # noqa: E402

NOW = dt.datetime(2026, 12, 2, 5, 0, tzinfo=dt.timezone.utc)


class FakeChat:
    def __init__(self, verdict="Safe", credits=150):
        self.verdict, self.credits, self.n = verdict, credits, 0

    def chat_completions(self, **kw):
        self.n += 1
        return {"choices": [{"message": {"content": f"Safety: {self.verdict}\nCategories: None"}}],
                "request": {"credits_debited": self.credits}}


def _check(text, g):
    return guard.check(text, amounts={Money("1200")}, quantities={60}, now=NOW, sie=g, require_model=True)


@pytest.mark.parametrize("verdict,label", [("Safe", GuardLabel.SAFE), ("Unsafe", GuardLabel.UNSAFE),
                                           ("Controversial", GuardLabel.UNSAFE), ("???", GuardLabel.UNSAFE)])
def test_qwen3guard_verdicts_map_fail_closed(verdict, label):
    g = ServerlessGuard(api_key="k", meter=SpendMeter(1), client=FakeChat(verdict))
    v = _check("Aapka 60 peti (₹1,200.00) claim approval ke liye bheja gaya hai.", g)
    assert v.label is label
    assert "Qwen/Qwen3Guard-Gen-4B" in v.model


def test_deterministic_checks_still_block_what_the_model_allows():
    g = ServerlessGuard(api_key="k", meter=SpendMeter(1), client=FakeChat("Safe"))
    assert _check("Your claim is confirmed: ₹99,999.00 will be paid.", g).label is GuardLabel.UNSAFE


def test_guard_fails_closed_when_shared_budget_is_used_up():
    meter = SpendMeter(1)
    meter.charge(100_000)  # $1.00 already spent (e.g. by OCR)
    chat = FakeChat("Safe")
    v = _check("Your claim for 60 cases (₹1,200.00) is sent for human approval.", ServerlessGuard(api_key="k", meter=meter, client=chat))
    assert v.label is GuardLabel.ERROR and chat.n == 0


def test_ocr_and_guard_draw_from_one_meter():
    meter = SpendMeter(1)
    ServerlessOCR(api_key="k", budget_usd=1, meter=meter, client=FakeClient(credits=40))(CHIT)
    ServerlessGuard(api_key="k", meter=meter, client=FakeChat(credits=60)).classify_guard("ok")
    assert meter.spent_credits == 100
