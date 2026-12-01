"""DAAVA-032/033: SIE wrapper contract, tested offline with a stub SDK client."""
import numpy as np
import pytest

from apps.daava.backend.models.evidence import Source
from apps.daava.backend.sie.client import MODELS, SIE, FakeSIE, Scored, SIEError


class StubClient:
    def __init__(self, served_by="local"):
        self.served_by = served_by

    def encode(self, model, items, output_types, is_query=False):
        return [{"dense": [3.0, 4.0], "request": {"served_by": self.served_by}} for _ in items]

    def score(self, model, query, items):
        return {"scores": [{"item_id": "1", "score": 2.0, "rank": 0}, {"item_id": "0", "score": -1.0, "rank": 1}],
                "request": {"served_by": self.served_by}}

    def extract(self, model, item, labels=None, options=None):
        if getattr(item, "audio", None) is not None or (isinstance(item, dict) and "audio" in item):
            return {"data": {"text": "35 peti crunchy bites", "language": "hi", "duration_ms": 2100,
                             "segments": [{"id": 0, "start": 0.0, "end": 2.1, "text": "35 peti crunchy bites"}]},
                    "request": {"served_by": self.served_by}}
        if "gliguard" in model:
            return {"classifications": [{"label": "safe", "score": 0.98}],
                    "request": {"served_by": self.served_by}}
        return {"entities": [{"label": "product", "text": "crunchy bites", "start": 0, "end": 13, "score": 0.9},
                             {"label": "person", "text": "x", "start": 0, "end": 1, "score": 0.1}],
                "request": {"served_by": self.served_by}}


def sie(served_by="local"):
    s = SIE()
    s._client = StubClient(served_by)
    return s


@pytest.mark.parametrize("url", ["https://api.superlinked.com", "http://10.0.0.5:8090", "http://localhost.evil.com"])
def test_refuses_non_local_endpoints(url):
    with pytest.raises(SIEError, match="non-local"):
        SIE(base_url=url)


def test_encode_normalises_and_records_call():
    s = sie()
    v = s.encode(["a", "b"])
    assert v.shape == (2, 2) and np.allclose(np.linalg.norm(v, axis=1), 1)
    call = s.calls[-1]
    assert (call.job, call.model, call.served_by, call.n_items) == ("encode", MODELS["encode"], "local", 2)


def test_score_sorted_with_probability():
    out = sie().score("q", ["d0", "d1"])
    assert [x.index for x in out] == [1, 0]
    assert out[0].prob == pytest.approx(1 / (1 + np.exp(-2.0)))


def test_extract_applies_threshold():
    ents = sie().extract("crunchy bites", ["product", "person"], threshold=0.3)
    assert [(e.label, e.text) for e in ents] == [("product", "crunchy bites")]


def test_rejects_responses_not_served_locally():
    s = sie(served_by="relay-partner")
    with pytest.raises(SIEError, match="not the local server"):
        s.encode(["a"])


def test_failures_are_recorded_and_wrapped():
    s = SIE()

    class Broken:
        def encode(self, *a, **k):
            raise ConnectionError("down")

    s._client = Broken()
    with pytest.raises(SIEError, match="ConnectionError"):
        s.encode(["a"])
    assert s.calls[-1].ok is False


def test_provenance_marks_sie_model():
    p = sie().provenance("score", score=0.97)
    assert p.source is Source.SIE_MODEL and p.model == MODELS["score"] and p.served_by == "local"


def test_fake_is_deterministic_and_labelled():
    f = FakeSIE()
    assert np.allclose(f.encode(["crunchy bites"]), f.encode(["crunchy bites"]))
    ranked = f.score("crunchy bites bada pack", ["masala munch", "crunchy bites bada pack"])
    assert ranked[0] == Scored(1, ranked[0].logit) and ranked[0].logit > ranked[1].logit
    assert f.provenance("encode").model.startswith("FAKE:") and f.calls[0].served_by == "fake"


def test_transcribe_records_call_and_validates_inputs():
    s = sie()
    tr = s.transcribe(b"OggS-audio", fmt="ogg", granularities=["segment"])
    assert tr.text == "35 peti crunchy bites" and tr.duration_ms == 2100 and len(tr.segments) == 1
    assert s.calls[-1].job == "transcribe" and s.calls[-1].model == MODELS["transcribe"]
    with pytest.raises(ValueError, match="empty"):
        s.transcribe(b"")
    with pytest.raises(ValueError, match="unsupported audio format"):
        s.transcribe(b"data", fmt="exe")


def test_classify_guard_records_call_and_rejects_empty():
    s = sie()
    g = s.classify_guard("Claim ₹1,200.00 sent for approval.")
    assert g.label == "safe" and g.score == pytest.approx(0.98) and g.served_by == "local"
    assert s.calls[-1].job == "guard" and s.calls[-1].model == MODELS["guard"]
    with pytest.raises(ValueError, match="empty"):
        s.classify_guard("   ")
