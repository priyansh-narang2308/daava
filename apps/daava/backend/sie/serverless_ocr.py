"""Photo OCR on SIE Serverless (opt-in, paid, hard budget cap).

Measured on the synthetic chit set (evals/serverless/ocr_eval.py): LightOnOCR-3-4B found 21/24 expected
phrases vs 7/24 for local Tesseract, and it is the only engine here that reads Devanagari usefully.

Off unless DAAVA_OCR=sie-serverless, SIE_API_KEY and DAAVA_SERVERLESS_BUDGET_USD (0 < budget <= 5) are set.
Every call records credits_debited (1 credit = $0.00001); once spend reaches the budget the engine
refuses further calls, and the pipeline falls back to local Tesseract.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from ..ingestion.image import ImageOcrResult, OcrUnavailableError, detect_image_format, ocr_result
from .spend import BudgetExhausted, SpendMeter

SERVERLESS_URL = "https://api.superlinked.com"
DEFAULT_OCR_MODEL = "lightonai/LightOnOCR-3-4B"


@dataclass
class ServerlessOCR:
    api_key: str = field(repr=False)
    budget_usd: float
    model: str = DEFAULT_OCR_MODEL
    base_url: str = SERVERLESS_URL
    timeout_s: float = 120.0
    client: Any = None
    meter: SpendMeter | None = None
    calls: list[dict] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.api_key:
            raise ValueError("ServerlessOCR needs SIE_API_KEY")
        if self.meter is None:
            self.meter = SpendMeter(self.budget_usd)
        if self.client is None:
            from sie_sdk import SIEClient

            # remote="forbid": no Relay hand-off to partner providers for customer images.
            self.client = SIEClient(base_url=self.base_url, api_key=self.api_key, timeout_s=self.timeout_s, remote="forbid")

    @property
    def spent_credits(self) -> float:
        return self.meter.spent_credits

    @property
    def spent_usd(self) -> float:
        return self.meter.spent_usd

    def __call__(self, data: bytes) -> ImageOcrResult:
        from sie_sdk.types import Item

        fmt = detect_image_format(data)
        try:
            self.meter.check()
        except BudgetExhausted as e:
            raise OcrUnavailableError(str(e)) from e
        t0 = time.perf_counter()
        try:
            res = self.client.extract(self.model, Item(images=[{"data": data, "format": "jpeg" if fmt == "jpg" else fmt}]))
        except Exception as e:  # noqa: BLE001 - surfaced as OCR unavailable; pipeline falls back
            self.calls.append({"model": self.model, "ok": False, "error": type(e).__name__,
                               "ms": round((time.perf_counter() - t0) * 1000, 1)})
            raise OcrUnavailableError(f"SIE OCR via {self.model} failed: {type(e).__name__}") from e
        credits = float(((res.get("request") or {}).get("credits_debited")) or 0)
        self.meter.charge(credits)
        self.calls.append({"model": self.model, "ok": True, "credits": credits,
                           "ms": round((time.perf_counter() - t0) * 1000, 1)})
        ents = res.get("entities") or []
        text = ents[0].get("text", "") if ents else ""
        return ocr_result(text, data, engine=f"sie-serverless:{self.model}")
