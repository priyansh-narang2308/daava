"""DAAVA-021: data manifest (sha256 of every data file) and the dev/test split.

    cd apps/daava && uv run python scripts/make_manifest.py

Split rule (deterministic, no randomness): messages are grouped by `group` (a
hand-written base and its templated variants never straddle the split). Groups
tagged `seen_during_tuning` (the demo cases used to hand-set thresholds on
2026-12-01) go to dev. The remaining groups are ordered, per (language, must-ask) stratum,
by sha256(group) and alternate test, dev, test, dev ... so each language and both
kinds of message land in both splits. Re-running produces byte-identical output.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
MANIFEST = DATA / "MANIFEST.json"
SKIP = {"MANIFEST.json", ".DS_Store", "daava.db", "daava.db-wal", "daava.db-shm"}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def split(rows: list[dict], frozen: dict[str, str] | None = None) -> dict[str, list[str]]:
    """`frozen` ({message id: side}) from the existing manifest: once assigned, a group never moves,
    even if a later relabel would change its stratum."""
    groups: dict[str, list[dict]] = {}
    for r in rows:
        groups.setdefault(r["group"], []).append(r)
    side: dict[str, str] = {}
    for g, members in groups.items():
        sides = {frozen[m["id"]] for m in members if frozen and m["id"] in frozen}
        assert len(sides) <= 1, f"group {g} straddles the frozen split"
        if sides:
            side[g] = sides.pop()
    groups = {g: m for g, m in groups.items() if g not in side}
    by_lang: dict[str, list[str]] = {}
    for g, members in groups.items():
        if any("seen_during_tuning" in m["tags"] for m in members):
            side[g] = "dev"
        else:
            by_lang.setdefault((members[0]["language"], members[0]["ambiguous"]), []).append(g)
    for gs in by_lang.values():
        for i, g in enumerate(sorted(gs, key=lambda g: hashlib.sha256(g.encode()).hexdigest())):
            side[g] = "test" if i % 2 == 0 else "dev"
    return {s: sorted(r["id"] for r in rows if side[r["group"]] == s) for s in ("dev", "test")}


def build() -> dict:
    files = {p.relative_to(DATA).as_posix(): sha(p) for p in sorted(DATA.rglob("*"))
             if p.is_file() and p.name not in SKIP and "runtime" not in p.relative_to(DATA).parts}
    rows = [json.loads(line) for line in (DATA / "messages" / "messages.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()]
    frozen = None
    if MANIFEST.exists():
        old = json.loads(MANIFEST.read_text(encoding="utf-8"))["messages"]["splits"]
        frozen = {i: s for s, ids in old.items() for i in ids}
    splits = split(rows, frozen)
    by_id = {r["id"]: r for r in rows}
    stats = {s: {"n": len(ids),
                 "languages": dict(sorted(Counter(by_id[i]["language"] for i in ids).items())),
                 "must_abstain_or_ask": sum(by_id[i]["ambiguous"] for i in ids),
                 "statuses": dict(sorted(Counter(by_id[i]["expect"]["status"] for i in ids).items()))}
             for s, ids in splits.items()}
    return {"note": "Fictional data only. Tune on dev; test is frozen and reported once. Small n: "
                    "results on this set are indicative, not general accuracy.",
            "files": files,
            "messages": {"n": len(rows), "stats": stats, "splits": splits}}


def main() -> int:
    MANIFEST.write_text(json.dumps(build(), ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))["messages"]["stats"]
    print(json.dumps(m, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
