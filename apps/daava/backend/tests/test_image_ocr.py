"""Tests for local Tesseract image OCR ingestion, /claims/ocr, and WhatsApp image flow (DAAVA-042)."""
from __future__ import annotations

import datetime as dt
import io
import json
import shutil
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont
import pytest

from apps.daava.backend.api.app import build_app
from apps.daava.backend.engine.pipeline import Daava
from apps.daava.backend.ingestion.image import (
    InvalidImageError,
    OcrUnavailableError,
    detect_image_format,
    extract_image_text,
)
from apps.daava.backend.ingestion.world import load_world
from apps.daava.backend.models.message import InboundMessage
from apps.daava.backend.models.money import Money
from apps.daava.backend.sie.client import FakeSIE
from kit.mocks import parse_webhook

DATA = Path(__file__).resolve().parents[2] / "data"


def _render_receipt_png(lines: list[str]) -> bytes:
    img = Image.new("RGB", (1100, 420), color="white")
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=28)
    y = 30
    for ln in lines:
        draw.text((40, y), ln, fill="black", font=font)
        y += 70
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_detect_image_format_and_missing_binary_error():
    png = _render_receipt_png(["Invoice No. NTL/26-27/1142"])
    assert detect_image_format(png) == "png"

    with pytest.raises(InvalidImageError, match="magic bytes"):
        detect_image_format(b"not an image")

    with pytest.raises(InvalidImageError, match="empty"):
        detect_image_format(b"")

    with pytest.raises(OcrUnavailableError, match="not found"):
        extract_image_text(png, tesseract_bin="/nonexistent/bin/tesseract")


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="local tesseract binary not installed")
def test_local_tesseract_extracts_invoice_image_and_feeds_whatsapp_pipeline():
    png = _render_receipt_png([
        "Sharma Kirana Store",
        "Invoice No: NTL/26-27/1142",
        "Product: Crunchy Bites 200g",
        "Claimed: 60 cases",
    ])
    res = extract_image_text(png)
    assert res.engine == "tesseract-local"
    assert res.image_format == "png"
    assert "NTL/26/27/1142" in [inv for inv, _ in res.invoices]
    assert 60 in res.quantities

    class StubImgMedia:
        def fetch(self, _url: str) -> bytes:
            return png

    daava = Daava(load_world(DATA), FakeSIE(), media=StubImgMedia())
    app = build_app(daava, "test-secret", env_name="development")
    client = TestClient(app)

    ocr_resp = client.post("/claims/ocr", content=png)
    assert ocr_resp.status_code == 200
    body = ocr_resp.json()
    assert body["ok"] is True
    assert 60 in body["quantities"]

    bad_resp = client.post("/claims/ocr", content=b"plain text")
    assert bad_resp.status_code == 400

    # End-to-end WhatsApp MessageFormat.IMAGE handling through Daava
    wa_event = {
        "type": "whatsapp.message.received",
        "data": {
            "message": {
                "id": "wamid.IMG001",
                "from": "919800000101",
                "type": "image",
                "kapso": {
                    "has_media": True,
                    "content": "Winter scheme claim image attached",
                    "media_data": {
                        "content_type": "image/png",
                        "filename": "receipt.png",
                        "url": "https://api.kapso.ai/v1/media/img001",
                    },
                },
            },
            "conversation": {"id": "conv-img"},
        },
    }
    parsed = parse_webhook(json.dumps(wa_event).encode("utf-8"))[0]
    msg = InboundMessage.from_kapso(parsed, received_at=dt.datetime(2026, 12, 2, 5, 0, tzinfo=dt.timezone.utc))
    out = daava.handle(msg)
    assert out.status == "PENDING_APPROVAL"
    assert out.dossier is not None
    assert Money(out.dossier["amount"]) == Money("1200")
