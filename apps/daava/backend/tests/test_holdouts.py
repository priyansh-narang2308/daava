"""Blind held-out sets (holdout2, holdout3): schema, labels, lock, and no tuning code reads them."""
import json
from pathlib import Path

import pytest

from apps.daava.backend.evals.dataset import HeldOutSplitLocked, holdout_path, load_holdout

APP = Path(__file__).resolve().parents[2]
SKUS = {"KF-CB-200", "KF-CB-075", "KF-CW-060", "KF-CW-120", "KF-MM-150", "KF-MM-400"}


SETS = ["holdout2", "holdout3", "holdout4"]


@pytest.mark.parametrize("name", SETS)
def test_locked_without_final_report(name):
    with pytest.raises(HeldOutSplitLocked):
        load_holdout(name)


@pytest.mark.parametrize("name", SETS)
def test_schema_and_labels(name):
    rows = load_holdout(name, final_report=True)
    raw = {json.loads(x)["key"] for x in (holdout_path(name).parent / "raw.jsonl").read_text(encoding="utf-8")
           .splitlines()}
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
        assert "holdout" not in p.read_text(encoding="utf-8")


def test_holdouts_are_different_texts():
    loaded = [load_holdout(n, final_report=True) for n in SETS]
    for i in range(len(loaded)):
        for j in range(i + 1, len(loaded)):
            assert not {r["text"] for r in loaded[i]} & {r["text"] for r in loaded[j]}
            assert {r["seed"] for r in loaded[i]}.isdisjoint({r["seed"] for r in loaded[j]})
