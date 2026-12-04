"""Compare SIE Serverless OCR models with local Tesseract on the synthetic handwritten chit.

Paid: each extract call debits SIE credits. Run with --dry-run first (free /v1/estimate quotes).
Writes evals/results/ocr_probe_<ts>.json with the text, latency and credits_debited per call.
"""
from __future__ import annotations
import argparse, base64, json, os, shutil, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path
from sie_sdk import SIEClient
from sie_sdk.types import Item

ROOT = Path(__file__).resolve().parents[2]
IMG = ROOT / "data/images/chit_verma_crunchy.jpg"
MODELS = ["zai-org/GLM-OCR", "lightonai/LightOnOCR-3-4B"]
EXPECT = ["verma provision store", "crunchy bites chhota pack", "40 peti"]


def score(text: str) -> dict:
    t = " ".join(text.lower().split())
    return {k: (k in t) for k in EXPECT}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    data = IMG.read_bytes()
    c = SIEClient(base_url="https://api.superlinked.com", api_key=os.environ["SIE_API_KEY"], timeout_s=300)
    out = {"image": str(IMG.relative_to(ROOT)), "bytes": len(data), "runs": [], "at": datetime.now(timezone.utc).isoformat()}
    body = {"items": [{"images": [{"data": base64.b64encode(data).decode(), "format": "jpeg"}]}]}
    for m in MODELS:
        try:
            est = c.estimate(f"/v1/extract/{m}", body)
            print(m, "estimate:", est)
        except Exception as e:  # noqa: BLE001
            print(m, "estimate failed:", type(e).__name__, str(e)[:300])
    if a.dry_run:
        return 0
    tess = shutil.which("tesseract")
    if tess:
        t0 = time.perf_counter()
        txt = subprocess.run([tess, str(IMG), "-", "-l", "eng"], capture_output=True, text=True).stdout
        out["runs"].append({"engine": "tesseract-local", "text": txt, "latency_s": round(time.perf_counter() - t0, 3),
                            "credits_debited": 0, "found": score(txt)})
    for m in MODELS:
        t0 = time.perf_counter()
        try:
            r = c.extract(m, Item(images=[{"data": data, "format": "jpeg"}]))
            txt = r["entities"][0]["text"] if r.get("entities") else ""
            cred = (r.get("request") or {}).get("credits_debited")
            out["runs"].append({"engine": f"sie-serverless:{m}", "text": txt, "latency_s": round(time.perf_counter() - t0, 3),
                                "credits_debited": cred, "found": score(txt)})
        except Exception as e:  # noqa: BLE001
            out["runs"].append({"engine": f"sie-serverless:{m}", "error": f"{type(e).__name__}: {str(e)[:300]}",
                                "latency_s": round(time.perf_counter() - t0, 3)})
    p = ROOT / "evals/results" / f"ocr_probe_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    p.write_text(json.dumps(out, ensure_ascii=False, indent=2))
    for r in out["runs"]:
        print(r["engine"], r.get("latency_s"), "credits", r.get("credits_debited"), r.get("found"), "|", (r.get("text") or r.get("error", ""))[:200].replace("\n", " / "))
    print("wrote", p.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
