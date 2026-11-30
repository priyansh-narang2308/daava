"""Outbound guard, deterministic v1 (minimal DAAVA-037).

Fail-closed checks on every reply before it can be marked sendable:
* every rupee amount in the text is one the dossier allows;
* every case count in the text is one the dossier allows;
* no promise of payment ("pakka milega", "will be paid", ...);
* no Indian ID numbers or phone numbers (kit.india.find_pii).
DECISION-02 (which SIE guard model, if any, under zero spend) is still open;
Qwen3Guard is Serverless-only, so this deterministic guard is the default.
"""
from __future__ import annotations

import datetime as dt
import re

from kit.india import find_pii, to_ascii_digits

from ..models.evidence import sha256_hex
from ..models.message import GuardLabel, GuardVerdict
from ..models.money import Money

GUARD_MODEL = "daava-guard-deterministic-v1"
PROMISES = ["guarantee", "guaranteed", "will be paid", "payment done", "credited to your account", "pakka",
            "mil jayega", "paisa aa jayega", "पक्का", "मिल जाएगा", "पैसा आ जाएगा"]
_AMOUNT = re.compile(r"₹\s?([0-9][0-9,]*(?:\.\d{1,2})?)")
_CASES = re.compile(r"(\d[\d,]*)\s*(?:peti|cases?|पेटी)", re.IGNORECASE)


def check(text: str, *, amounts: set[Money], quantities: set[int], now: dt.datetime) -> GuardVerdict:
    problems: list[str] = []
    plain = to_ascii_digits(text)
    for m in _AMOUNT.finditer(plain):
        if Money(m.group(1)) not in amounts:
            problems.append(f"amount ₹{m.group(1)} not in dossier")
    for m in _CASES.finditer(plain):
        if int(m.group(1).replace(",", "")) not in quantities:
            problems.append(f"quantity {m.group(1)} not in dossier")
    low = text.lower()
    problems += [f"promise: {p}" for p in PROMISES if p in low]
    problems += [f"pii: {s['label']}" for s in find_pii(text)]
    return GuardVerdict(label=GuardLabel.UNSAFE if problems else GuardLabel.SAFE, checked_sha256=sha256_hex(text),
                        model=GUARD_MODEL, served_by=None, categories=tuple(problems), checked_at=now)
