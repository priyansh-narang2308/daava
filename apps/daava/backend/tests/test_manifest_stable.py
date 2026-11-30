"""DAAVA-021: the manifest regenerates byte-identically, the split is sane, and test ids stay out of code."""
import importlib.util
import json
import re
from pathlib import Path

import pytest

from apps.daava.backend.evals.dataset import HeldOutSplitLocked, load_messages

APP = Path(__file__).resolve().parents[2]
SCRIPT = APP / "scripts" / "make_manifest.py"


def _make_manifest():
    spec = importlib.util.spec_from_file_location("make_manifest", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_manifest_regenerates_byte_identically():
    m = _make_manifest()
    fresh = json.dumps(m.build(), ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    assert fresh == m.MANIFEST.read_text(encoding="utf-8"), "data changed: run scripts/make_manifest.py"


def test_split_is_disjoint_complete_and_keeps_groups_together():
    dev, test = load_messages("dev"), load_messages("test", final_report=True)
    assert not {r["id"] for r in dev} & {r["id"] for r in test}
    assert len(dev) + len(test) == sum(1 for _ in (APP / "data" / "messages" / "messages.jsonl").open(encoding="utf-8"))
    assert not {r["group"] for r in dev} & {r["group"] for r in test}
    for split in (dev, test):
        assert {r["language"] for r in split} == {"en", "hi-Latn", "hi-Deva"}
        assert any(r["ambiguous"] for r in split) and any(not r["ambiguous"] for r in split)
    assert all("seen_during_tuning" not in r["tags"] for r in test)


def test_test_split_locked_for_tuning():
    with pytest.raises(HeldOutSplitLocked):
        load_messages("test")


def test_test_ids_never_appear_in_code():
    test_ids = {r["id"] for r in load_messages("test", final_report=True)}
    pattern = re.compile(r"MSG-\d{3}")
    code = [p for d in ("scripts", "backend", "evals") for p in (APP / d).rglob("*.py")
            if "tests" not in p.parts]
    for p in code:
        leaked = set(pattern.findall(p.read_text(encoding="utf-8"))) & test_ids
        assert not leaked, f"{p.relative_to(APP)} names held-out ids {sorted(leaked)}"
