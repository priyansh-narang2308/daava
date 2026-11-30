"""Generic demo: a PII-safe knowledge-base assistant. FICTIONAL data. Not a product.

It exists to prove the kit end to end (planner -> tools -> SIE perception -> deterministic
verifiers -> trace -> UI/eval). On Dec 5, copy this file and replace the tools, data and
verifiers with the ones the official problem statement needs (see PLUG_IN_THE_PS.md).

    python -m examples.kb_agent "Customer 9876543210 wants a refund of 12 hazaar, delivered 3 days ago"
    KIT_PLANNER=scripted KIT_PERCEPTION=fake python -m examples.kb_agent "..."   # offline
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from kit import india
from kit.agent import Agent
from kit.config import SETTINGS
from kit.llm import ScriptedPlanner
from kit.retrieval import HybridIndex
from kit.tools import ToolRegistry

DOCS = [json.loads(l) for l in (Path(__file__).parent / "data" / "kb.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]

SYSTEM = """You are a support assistant for a fictional Indian distributor.
Answer only from the knowledge base; call search_kb before answering. Messages may be in English,
Hinglish or Hindi. Use parse_amount for money and check_id for any Aadhaar/GSTIN/PAN you see.
Never repeat personal identifiers: call redact_pii on the customer text and quote only the redacted form.
End your answer with the cited ids in square brackets, e.g. [kb-01]."""

_index: HybridIndex | None = None


def index() -> HybridIndex:
    global _index
    if _index is None:
        _index = HybridIndex(DOCS)
    return _index


def build_tools() -> ToolRegistry:
    reg = ToolRegistry()

    @reg.tool
    def search_kb(query: str, k: int = 3) -> list[dict]:
        """Search the policy knowledge base (multilingual hybrid retrieval with reranking).

        Args:
            query: what to look for, in any language or script.
            k: number of passages to return.
        """
        return [{"id": h["id"], "text": h["text"], "score": h["score"]} for h in index().search(query, k=k)]

    @reg.tool
    def redact_pii(text: str) -> dict:
        """Mask Aadhaar, PAN, GSTIN, phone, email, UPI and keys (regex + checksums).

        Args:
            text: raw customer text.
        """
        red, spans = india.redact(text)
        return {"redacted": red, "found": [s["label"] for s in spans]}

    @reg.tool
    def parse_amount(text: str) -> dict:
        """Normalise an Indian money expression ('12 hazaar', '2.5 lakh', '₹1,20,000') to a number.

        Args:
            text: just the amount phrase.
        """
        v = india.parse_amount(text)
        return {"value": v, "formatted": india.fmt_inr(v) if v is not None else None}

    @reg.tool
    def check_id(value: str) -> dict:
        """Validate an Indian identifier's format and checksum.

        Args:
            value: Aadhaar, GSTIN or PAN string.
        """
        return {"aadhaar": india.is_aadhaar(value), "gstin": india.is_gstin(value), "pan": india.is_pan(value)}

    return reg


# ------------------------------------------------------------------ verifiers (deterministic)
def cites_real_docs(trace) -> tuple[bool, str]:
    ids = set(re.findall(r"kb-\d+", str(trace.final)))
    known = {d["id"] for d in DOCS}
    if not ids:
        return False, "answer cites no knowledge-base id"
    if ids - known:
        return False, f"answer cites unknown ids {sorted(ids - known)}"
    return True, f"cites {sorted(ids)}"


def no_pii_leak(trace) -> tuple[bool, str]:
    spans = india.find_pii(str(trace.final))
    return (False, f"answer leaks {[s['label'] for s in spans]}") if spans else (True, "no PII in answer")


VERIFIERS = [cites_real_docs, no_pii_leak]


# ------------------------------------------------------------------ offline planner (demo fallback)
def _plan(task: str):
    steps = [("redact_pii", {"text": task}), ("search_kb", {"query": india.redact(task)[0], "k": 3})]
    m = re.search(r"(₹\s?[\d,]+|\d[\d,.]*\s*(?:lakh|hazaar|hazar|k|crore)\b)", task, re.I)
    if m:
        steps.append(("parse_amount", {"text": m.group(1)}))
    return steps


def _finalize(task, outs):
    red, hits = outs[0], outs[1] or []
    amt = outs[2] if len(outs) > 2 else None
    top = hits[0] if hits else {"id": "kb-00", "text": "No policy found."}
    a = f" Amount understood as {amt['formatted']}." if amt and amt.get("formatted") else ""
    return f"Request: {red['redacted']}.{a} Relevant policy: {top['text']} [{top['id']}]"


def make_agent(planner: str | None = None) -> Agent:
    p = planner or SETTINGS.planner
    return Agent(SYSTEM, build_tools(), planner=ScriptedPlanner(_plan, _finalize) if p == "scripted" else None,
                 verifiers=VERIFIERS)


if __name__ == "__main__":
    task = " ".join(sys.argv[1:]) or "Customer 9876543210 wants a refund of 12 hazaar, delivered 3 days ago. Allowed?"
    tr = make_agent().run(task)
    print(json.dumps({"status": tr.status, "final": tr.final, "summary": tr.summary()}, ensure_ascii=False, indent=2))
