"""Holdout-2 fixtures: schema, labels, lock, and no tuning code reads it."""
import json
from pathlib import Path

import pytest

from apps.daava.backend.evals.dataset import HOLDOUT2, HeldOutSplitLocked, load_holdout2

APP = Path(__file__).resolve().parents[2]
SKUS = {"KF-CB-200", "KF-CB-075", "KF-CW-060", "KF-CW-120", "KF-MM-150", "KF-MM-400"}


def test_locked_without_final_report():
    with pytest.raises(HeldOutSplitLocked):
        load_holdout2()


def test_schema_and_labels():
    rows = load_holdout2(final_report=True)
    raw = {json.loads(x)["key"] for x in (HOLDOUT2.parent / "raw.jsonl").read_text(encoding="utf-8").splitlines()}
    assert len(rows) >= 36 and {r["key"] for r in rows} <= raw
    for r in rows:
        e = r["expect"]
        assert r["language"] in {"en", "hi-Latn", "hi-Deva"} and r["writer"] == "gemma4:e2b"
        assert e["sku_text"] in SKUS | {"ABSTAIN"} and set(e["options"]) <= SKUS
        assert e["options"] == [] or e["sku_text"] == "ABSTAIN"
    assert sum(r["expect"]["sku_text"] == "ABSTAIN" for r in rows) >= 8


def test_writer_prompt_never_shows_aliases():
    src = (APP / "scripts" / "make_holdout2.py").read_text(encoding="utf-8")
    assert "skus.csv\n" not in src.split('"""', 2)[2] and "load_world" not in src and "aliases" not in src.split('"""', 2)[2]


def test_tuning_code_never_reads_holdout2():
    for p in [APP / "scripts" / "calibrate_abstention.py", APP / "backend" / "evals" / "matching.py"]:
        assert "holdout2" not in p.read_text(encoding="utf-8")
