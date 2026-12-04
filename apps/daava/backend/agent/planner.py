"""Local Ollama + deterministic Scripted planner orchestration for Daava (DAAVA-054).

The LLM selects tools and composes the final response; all numbers, dates, slab rules,
and reply templates come deterministically from tools and pass 6 fail-closed verifiers.
If verification fails after repair, the run escalates to ON_HOLD instead of returning done.
"""
from __future__ import annotations

import datetime as dt
from typing import Any

from kit.agent import Agent
from kit.llm import LocalPlanner, ScriptedPlanner
from kit.telemetry import Trace

from ..engine.pipeline import GLINER_LABELS, Daava
from ..ingestion.pdf import find_invoice_numbers
from ..matching.extract import detect_language, find_quantities
from ..matching.matcher import Outcome, decide
from ..matching.scheme import resolve_scheme
from ..models.claim import ClaimStatus
from .tools import build_daava_tools
from .verifiers import all_verifiers

SYSTEM_PROMPT = (
    "You are Daava, a scheme-claim reconciliation agent for Indian FMCG distributors. "
    "You MUST use ONLY the registered tools for extraction, matching, scheme resolution, entitlement, "
    "dossier creation, and reply drafting. Never compute money or dates in your own text, never fabricate "
    "SKU/party matches when tools report AMBIGUOUS or NO_MATCH (abstain and ask instead), always reply in "
    "the sender's detected language, and never claim approval before a human approves."
)


def build_scripted_planner(
    daava: Daava,
    *,
    sender_phone: str = "",
    received_on: str = "2026-12-02",
) -> ScriptedPlanner:
    """Deterministic scripted plan generator preserving tool-by-tool traces cleanly."""
    names = {code: s.name for code, s in daava.world.skus.items()}

    def plan_fn(task_text: str) -> list[tuple[str, dict[str, Any]]]:
        lang = detect_language(task_text)
        qtys = find_quantities(task_text)
        qty_val = qtys[0].cases if len({q.cases for q in qtys}) == 1 else 0
        refs = [inv for inv, _ in find_invoice_numbers(task_text)]
        spans = [sp.text for sp in daava.sie.extract(task_text, GLINER_LABELS) if sp.label == "product"]

        party = daava.world.party_by_phone(sender_phone) if sender_phone else None
        party_id = party.id if party else (decide(daava.party_index, task_text, daava.policy).owner or "")
        sku_dec = decide(daava.sku_index, task_text, daava.policy, extra_windows=spans, names=names)
        sku_code = sku_dec.owner or ""

        steps: list[tuple[str, dict[str, Any]]] = [
            ("extract_message_fields", {"text": task_text}),
            ("match_party", {"text": task_text, "sender_phone": sender_phone}),
            ("match_sku", {"text": task_text, "extra_spans": spans}),
        ]

        if not party_id or sku_dec.outcome is not Outcome.MATCH or not sku_code or qty_val <= 0:
            what_missing = "shop" if not party_id else ("product" if not sku_code else "quantity")
            steps.append(("draft_reply", {"kind": "ask_unknown", "lang": lang.value, "codes": what_missing}))
            return steps

        sch_res = resolve_scheme(
            daava.world.schemes.values(),
            sku_code=sku_code,
            party=daava.world.parties[party_id],
            invoice_lines=daava.world.lines_for(party_id, sku_code),
            claim_date=dt.date.fromisoformat(received_on),
        )
        steps.append(("resolve_claim_scheme", {"sku_code": sku_code, "party_id": party_id, "claim_date": received_on}))
        if sch_res.scheme is None:
            steps.append(("draft_reply", {"kind": "ask_unknown", "lang": lang.value, "codes": "scheme"}))
            return steps

        scheme_id = sch_res.scheme.id
        steps.append((
            "compute_entitlement",
            {
                "party_id": party_id,
                "sku_code": sku_code,
                "scheme_id": scheme_id,
                "claimed_qty": qty_val,
                "received_on": received_on,
                "invoice_refs": refs,
            },
        ))
        steps.append((
            "build_claim_dossier",
            {
                "party_id": party_id,
                "sku_code": sku_code,
                "scheme_id": scheme_id,
                "claimed_qty": qty_val,
                "received_on": received_on,
                "invoice_refs": refs,
                "lang": lang.value,
            },
        ))

        from ..models.erp import normalise_invoice_no
        from ..rules.engine import LineInput, claim_status, evaluate_line

        dec = evaluate_line(
            sch_res.scheme,
            LineInput(
                daava.world.parties[party_id],
                sku_code,
                qty_val,
                dt.date.fromisoformat(received_on),
                [normalise_invoice_no(r) for r in refs],
            ),
            daava._ledger_view(party_id, sku_code),  # noqa: SLF001
        )
        st = claim_status([dec])
        reply_kind = (
            "pending" if st is ClaimStatus.PENDING_APPROVAL
            else "hold_other" if st is ClaimStatus.ON_HOLD
            else "no_entitlement"
        )
        steps.append((
            "draft_reply",
            {
                "kind": reply_kind,
                "lang": lang.value,
                "party_id": party_id,
                "sku_code": sku_code,
                "scheme_id": scheme_id,
                "qty": dec.eligible_qty,
                "amount": str(dec.amount.amount),
                "codes": ", ".join(dec.reason_codes),
            },
        ))
        return steps

    def finalize_fn(_task: str, outs: list[Any]) -> dict[str, Any]:
        dossier = next((o for o in outs if isinstance(o, dict) and "claim_id" in o and "rules" in o), None)
        draft = next((o for o in reversed(outs) if isinstance(o, dict) and "guard_label" in o), None)
        if dossier is not None:
            status = dossier["status"]
        else:
            status = ClaimStatus.NEEDS_CLARIFICATION.value
        return {
            "status": status,
            "dossier": dossier,
            "reply": draft,
        }

    return ScriptedPlanner(plan_fn, finalize_fn)


def build_daava_agent(
    daava: Daava,
    *,
    mode: str = "scripted",
    model: str = "qwen3.5:2b",
    sender_phone: str = "",
    received_on: str = "2026-12-02",
    serverless_planner: Any = None,
) -> Agent:
    """Create a `kit.agent.Agent` with a `scripted`, `local` (Ollama) or `sie-serverless` planner."""
    reg = build_daava_tools(daava)
    verifiers = all_verifiers(daava.world, ledger_for=daava._ledger_view)  # noqa: SLF001
    if mode == "scripted":
        planner = build_scripted_planner(daava, sender_phone=sender_phone, received_on=received_on)
        return Agent(SYSTEM_PROMPT, reg, planner=planner, verifiers=verifiers, repair_rounds=0, max_steps=10)
    if mode == "local":
        planner = LocalPlanner(model=model, think=False, timeout_s=120)
        return Agent(SYSTEM_PROMPT, reg, planner=planner, verifiers=verifiers, repair_rounds=1, max_steps=10)
    if mode == "sie-serverless":
        if serverless_planner is None:
            raise ValueError("mode 'sie-serverless' needs a configured SIEServerlessPlanner")
        return Agent(SYSTEM_PROMPT, reg, planner=serverless_planner, verifiers=verifiers, repair_rounds=1, max_steps=10)
    raise ValueError(f"unsupported planner mode: {mode!r}; expected 'scripted', 'local' or 'sie-serverless'")


def run_agent_claim(
    daava: Daava,
    text: str,
    *,
    sender_phone: str = "",
    received_on: str = "2026-12-02",
    mode: str = "scripted",
    model: str = "qwen3.5:2b",
    save_trace: bool = False,
    serverless_planner: Any = None,
) -> dict[str, Any]:
    """Execute one inbound claim through tools + planner + 6 fail-closed verifiers."""
    agent = build_daava_agent(
        daava,
        mode=mode,
        model=model,
        sender_phone=sender_phone,
        received_on=received_on,
        serverless_planner=serverless_planner,
    )
    task = text if mode == "scripted" else (
        f"Process WhatsApp claim (sender_phone={sender_phone or 'unknown'}, received_on={received_on}): {text}\n"
        "Call extract_message_fields, match_party, match_sku, resolve_claim_scheme, compute_entitlement, "
        "build_claim_dossier, and draft_reply in order before finishing."
    )
    trace: Trace = agent.run(task, save=save_trace)

    verify_failures = [
        {"name": s.name, "message": s.output}
        for s in trace.steps
        if s.kind == "verify" and not s.ok
    ]
    dossier = next(
        (s.output for s in reversed(trace.steps) if s.kind == "tool" and s.name == "build_claim_dossier" and s.ok),
        None,
    )
    reply = next(
        (s.output for s in reversed(trace.steps) if s.kind == "tool" and s.name == "draft_reply" and s.ok),
        None,
    )

    if trace.status != "done":
        final_status = ClaimStatus.ON_HOLD.value
    elif isinstance(trace.final, dict) and trace.final.get("status"):
        final_status = trace.final["status"]
    elif dossier:
        final_status = dossier["status"]
    else:
        final_status = ClaimStatus.NEEDS_CLARIFICATION.value

    return {
        "status": final_status,
        "trace_status": trace.status,
        "mode": mode,
        "model": (
            "scripted" if mode == "scripted"
            else f"sie-serverless:{serverless_planner.model}" if mode == "sie-serverless"
            else f"local:{model}"
        ),
        "spend_usd": trace.usd,
        "dossier": dossier,
        "reply": reply,
        "verifier_failures": verify_failures,
        "trace": trace.to_dict(),
    }
