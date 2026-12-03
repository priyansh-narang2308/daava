"""Outbound guard (DAAVA-036 / DAAVA-037): SIE guard model + deterministic verifier.

Fail-closed two-stage check on every outbound WhatsApp reply:
1. SIE Guard model (`fastino/gliguard-LLMGuardrails-300M` locally at $0 via `sie.classify_guard`):
   only an explicit `"safe"` label passes; `"unsafe"`, `"controversial"`, malformed labels,
   timeouts or SIE errors block the message.
2. Deterministic rules (`daava-guard-deterministic-v1`):
   * every rupee amount in the text is one the dossier allows;
   * every case count in the text is one the dossier allows;
   * no promise of payment ("pakka milega", "will be paid", ...);
   * no Indian ID numbers or phone numbers (`kit.india.find_pii`).
"""
from __future__ import annotations

import datetime as dt
import re

from kit.india import find_pii, to_ascii_digits

from ..models.evidence import sha256_hex
from ..models.message import GuardLabel, GuardVerdict
from ..models.money import Money
from ..sie.client import FakeSIE, MODELS, Perception
from .replies import FIXED_CLARIFICATIONS

GUARD_MODEL = "daava-guard-deterministic-v1"
PROMISES = ["guarantee", "guaranteed", "will be paid", "payment done", "credited to your account", "pakka",
            "mil jayega", "paisa aa jayega", "पक्का", "मिल जाएगा", "पैसा आ जाएगा"]
_AMOUNT = re.compile(r"₹\s?([0-9][0-9,]*(?:\.\d{1,2})?)")
_CASES = re.compile(r"(\d[\d,]*)\s*(?:peti|cases?|पेटी)", re.IGNORECASE)


def deterministic_problems(text: str, *, amounts: set[Money], quantities: set[int]) -> list[str]:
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
    return problems


def check(
    text: str,
    *,
    amounts: set[Money],
    quantities: set[int],
    now: dt.datetime,
    sie: Perception | None = None,
    require_model: bool = False,
) -> GuardVerdict:
    problems = deterministic_problems(
        text, amounts=amounts, quantities=quantities)
    digest = sha256_hex(text)

    if sie is None:
        if require_model:
            return GuardVerdict(
                label=GuardLabel.ERROR,
                checked_sha256=digest,
                model=MODELS["guard"],
                served_by=None,
                categories=tuple(
                    ["sie_guard_error: no guard model provided", *problems]),
                checked_at=now,
            )
        return GuardVerdict(
            label=GuardLabel.UNSAFE if problems else GuardLabel.SAFE,
            checked_sha256=digest,
            model=GUARD_MODEL,
            served_by=None,
            categories=tuple(problems),
            checked_at=now,
        )

    base_model = f"FAKE:{MODELS['guard']}" if isinstance(sie, FakeSIE) else getattr(
        sie, "models", MODELS).get("guard", MODELS["guard"])
    model_id = f"{base_model}+{GUARD_MODEL}"
    try:
        cls = sie.classify_guard(text)
    except Exception as exc:  # noqa: BLE001 - fail-closed on any guard model failure
        return GuardVerdict(
            label=GuardLabel.ERROR,
            checked_sha256=digest,
            model=model_id,
            served_by=None,
            categories=tuple(
                [f"sie_guard_error: {type(exc).__name__}", *problems]),
            checked_at=now,
        )

    if not isinstance(cls.label, str) or cls.label.strip().lower() != "safe":
        if text in FIXED_CLARIFICATIONS and not problems:
            # Known false positive (seen live 2026-12-03): the model flagged our own fixed question.
            # Allow only exact fixed templates with no deterministic problem; keep the model's verdict on record.
            notes = (f"sie_guard_overridden_fixed_template: {cls.label!r} ({cls.score:.2f})",)
            return GuardVerdict(label=GuardLabel.SAFE, checked_sha256=digest, model=model_id,
                                served_by=cls.served_by, categories=notes, checked_at=now)
        problems.insert(0, f"sie_guard: {cls.label!r} ({cls.score:.2f})")

    return GuardVerdict(
        label=GuardLabel.UNSAFE if problems else GuardLabel.SAFE,
        checked_sha256=digest,
        model=model_id,
        served_by=cls.served_by,
        categories=tuple(problems),
        checked_at=now,
    )
