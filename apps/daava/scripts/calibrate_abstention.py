"""DAAVA-051: calibrate the SKU matcher's abstention thresholds on the DEV split only.

    ./start_sie_local.sh                                         (repo root)
    cd apps/daava && uv run python scripts/calibrate_abstention.py

1. Runs perception once per dev message on local SIE (GLiNER spans, BM25, bge-m3,
   Qwen3 reranker) and saves those features.
2. Replays the decision rule over a threshold grid for each mode and picks one
   setting per mode with the rule fixed in backend/evals/matching.select()
   (fewest wrong matches, then most correct, then most conservative).
3. Writes evals/results/calibration_dev_<ts>.json (features, full curve, choice).

The test split is never loaded. No randomness: re-running on the same features
gives the same choice. n is small and fictional: the choice is indicative.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from dataclasses import asdict
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(APP.parents[1]), str(APP.parents[1] / "starter_kit")]

from apps.daava.backend.evals.dataset import MANIFEST, load_messages  # noqa: E402
from apps.daava.backend.evals.matching import Features, grid, metrics, select  # noqa: E402
from apps.daava.backend.matching.matcher import Mode  # noqa: E402


def calibrate(feats: list[Features], names: dict[str, str] | None = None) -> dict:
    """names=None turns the deterministic pack-size cue off (reported as its own row)."""
    out = {}
    for mode in Mode:
        curve = [(p, metrics(feats, p, mode, names)) for p in grid(mode)]
        chosen, m = select(curve)
        by_lang = {lang: metrics([f for f in feats if f.language == lang], chosen, mode, names)
                   for lang in sorted({f.language for f in feats})}
        out[mode.value] = {"chosen": asdict(chosen), "dev": m, "dev_by_language": by_lang,
                           "curve": [{"policy": asdict(p), **mm} for p, mm in curve]}
    return out


def main(argv=None) -> int:
    from apps.daava.backend.evals.matching import features
    from apps.daava.backend.ingestion.world import load_world
    from apps.daava.backend.matching.index import EntityIndex
    from apps.daava.backend.sie.client import SIE

    rows = load_messages("dev")
    world = load_world(APP / "data")
    sie = SIE()
    index = EntityIndex([(c, t) for c, s in world.skus.items() for t in s.search_texts], sie, use_rerank=True)
    feats = features(rows, index, sie)
    names = {c: s.name for c, s in world.skus.items()}
    result = {"with_size_cue": calibrate(feats, names), "without_size_cue": calibrate(feats)}
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    out = APP / "evals" / "results" / f"calibration_dev_{dt.datetime.now():%Y%m%d_%H%M%S}.json"
    out.write_text(json.dumps({
        "note": "DEV split only; fictional; small n. Thresholds chosen by backend/evals/matching.select().",
        "split": "dev", "n": len(rows), "messages_sha256": manifest["files"]["messages/messages.jsonl"],
        "backend": "local SIE 127.0.0.1:8090", "models": dict(sie.models),
        "modes": result, "features": [asdict(f) for f in feats],
    }, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    for cue, modes in result.items():
        for mode, r in modes.items():
            m = r["dev"]
            print(f"{cue:17s} {mode:20s} chosen={r['chosen']}  correct {m['correct']}/{m['answerable']}  "
                  f"wrong {m['wrong']}  abstain_recall {m['abstain_recall']}  option_recall {m['option_recall']}")
    print(f"wrote {out.relative_to(APP)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
