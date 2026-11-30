"""Load the labelled message set by split (DAAVA-021).

Thresholds, prompts and policies may be tuned on `dev` only. `test` is frozen in
data/MANIFEST.json and is opened only for a final report (`final_report=True`),
so a tuning script cannot read it by accident.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data"
MESSAGES = DATA / "messages" / "messages.jsonl"
MANIFEST = DATA / "MANIFEST.json"


class HeldOutSplitLocked(RuntimeError):
    """Raised when the held-out test split is requested without final_report=True."""


class ManifestMismatch(RuntimeError):
    """Raised when messages.jsonl no longer matches the frozen manifest."""


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_messages(split: str, *, final_report: bool = False) -> list[dict]:
    if split not in ("dev", "test"):
        raise ValueError("split must be 'dev' or 'test'")
    if split == "test" and not final_report:
        raise HeldOutSplitLocked("test split is held out; tune on dev, open test only for the final report")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if manifest["files"]["messages/messages.jsonl"] != _sha(MESSAGES):
        raise ManifestMismatch("messages.jsonl changed; run scripts/make_manifest.py and record why")
    ids = set(manifest["messages"]["splits"][split])
    rows = [json.loads(line) for line in MESSAGES.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [r for r in rows if r["id"] in ids]


HOLDOUT2 = DATA / "holdout2" / "messages.jsonl"


def load_holdout2(*, final_report: bool = False) -> list[dict]:
    """Holdout-2: paraphrase-heavy messages written blind to the alias list (scripts/make_holdout2.py).

    Never used for tuning; opened only for a final report.
    """
    if not final_report:
        raise HeldOutSplitLocked("holdout2 is held out; open it only for the final report")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if manifest["files"]["holdout2/messages.jsonl"] != _sha(HOLDOUT2):
        raise ManifestMismatch("holdout2/messages.jsonl changed; run scripts/make_manifest.py and record why")
    return [json.loads(line) for line in HOLDOUT2.read_text(encoding="utf-8").splitlines() if line.strip()]
