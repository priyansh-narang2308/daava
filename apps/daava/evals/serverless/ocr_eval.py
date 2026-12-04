"""Score local Tesseract vs an SIE Serverless OCR model (OCR_MODEL, default LightOnOCR-3-4B) on the synthetic chit set (data/images/ocr_set).

Metric: expected-phrase recall (shop, product, quantity per chit) after Unicode NFC, lowercase and
whitespace normalisation. Paid: about 25 credits ($0.00025) per GLM-OCR image. Writes evals/results/ocr_eval_<ts>.json.
"""
from __future__ import annotations
import json, os, shutil, subprocess, sys, time, unicodedata
from datetime import datetime
from pathlib import Path
from sie_sdk import SIEClient
from sie_sdk.types import Item

ROOT = Path(__file__).resolve().parents[2]
SET = ROOT / "data/images/ocr_set"
MODEL = os.environ.get("OCR_MODEL", "lightonai/LightOnOCR-3-4B")  # GLM-OCR also measured


def norm(s: str) -> str:
    return " ".join(unicodedata.normalize("NFC", s).lower().split())


def recall(text: str, expect: list[str]) -> list[bool]:
    t = norm(text)
    return [norm(e) in t for e in expect]


def main() -> int:
    truth = json.loads((SET / "truth.json").read_text())["items"]
    c = SIEClient(base_url="https://api.superlinked.com", api_key=os.environ["SIE_API_KEY"], timeout_s=300)
    tess = shutil.which("tesseract")
    rows, credits = [], 0
    for it in truth:
        data = (SET / it["file"]).read_bytes()
        row = {"id": it["id"], "language": it["language"], "expect": it["expect"]}
        t0 = time.perf_counter()
        tt = subprocess.run([tess, str(SET / it["file"]), "-", "-l", "eng"], capture_output=True, text=True).stdout if tess else ""
        row["tesseract"] = {"text": tt, "found": recall(tt, it["expect"]), "latency_s": round(time.perf_counter() - t0, 3)}
        t0 = time.perf_counter()
        r = c.extract(MODEL, Item(images=[{"data": data, "format": "jpeg"}]))
        gt = r["entities"][0]["text"] if r.get("entities") else ""
        cr = (r.get("request") or {}).get("credits_debited") or 0
        credits += cr
        row["sie_ocr"] = {"text": gt, "found": recall(gt, it["expect"]), "latency_s": round(time.perf_counter() - t0, 3), "credits_debited": cr}
        rows.append(row)
        print(it["id"], it["language"], "tess", sum(row["tesseract"]["found"]), "/", len(it["expect"]),
              "| sie", sum(row["sie_ocr"]["found"]), "/", len(it["expect"]), "|", gt.replace("\n", " / ")[:90])

    def agg(engine, lang=None):
        sel = [r for r in rows if lang is None or r["language"] == lang]
        hit = sum(sum(r[engine]["found"]) for r in sel)
        tot = sum(len(r["expect"]) for r in sel)
        return {"found": hit, "total": tot, "recall": round(hit / tot, 3) if tot else None}

    langs = sorted({r["language"] for r in rows})
    summary = {e: {"all": agg(e), **{l: agg(e, l) for l in langs}} for e in ("tesseract", "sie_ocr")}
    out = {"set": "data/images/ocr_set (8 synthetic rendered chits, not real handwriting)", "model": MODEL,
           "credits_debited_total": credits, "usd_total": credits / 100000, "summary": summary, "rows": rows}
    p = ROOT / "evals/results" / f"ocr_eval_{MODEL.split('/')[-1]}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    p.write_text(json.dumps(out, ensure_ascii=False, indent=2))
    print(json.dumps(summary, indent=1)); print("credits", credits, "usd", credits / 100000, "->", p.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
