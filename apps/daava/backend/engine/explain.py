"""Deterministic multilingual explanation builder (DAAVA-029).

Produces accountant-readable and retailer-language (EN / Hinglish / Hindi Devanagari)
explanations directly from `LineDecision`, `Scheme`, `Claim`, and grounded `EvidenceRef`
quotes. Never calls an LLM and never invents or recomputes numbers independently.
"""
from __future__ import annotations

import datetime as dt
from typing import Any

from ..models.claim import Claim
from ..models.evidence import EvidenceRef
from ..models.message import Language
from ..models.money import Money, fmt_inr
from ..models.scheme import Scheme
from ..rules.engine import LineDecision, LineDecisionKind, Outcome, RuleResult

_LOCALE_LANGS = (Language.EN, Language.HI_LATN, Language.HI_DEVA)


def _fmt_date(val: Any) -> str:
    if isinstance(val, dt.date):
        return val.strftime("%d %b %Y")
    return str(val)


def _fmt_val(val: Any) -> str:
    if isinstance(val, Money):
        return fmt_inr(val)
    if isinstance(val, (dt.date, dt.datetime)):
        return _fmt_date(val)
    if isinstance(val, (list, tuple, set, frozenset)):
        return ", ".join(str(x) for x in val) or "none"
    return str(val)


def _quote_cite(evidence: tuple[EvidenceRef, ...]) -> str:
    if not evidence:
        return ""
    e = evidence[0]
    page_tag = f" p.{e.page}" if e.page else ""
    return f'[{e.doc_id}{page_tag}: "{e.quote}"]'


_RULE_TEMPLATES: dict[str, dict[Language, str]] = {
    "R-104_PASS": {
        Language.EN: "SKU {sku} matches scheme eligibility, region, and retailer class. {cite}",
        Language.HI_LATN: "SKU {sku}, region aur retailer class is scheme ke liye valid hain. {cite}",
        Language.HI_DEVA: "SKU {sku}, क्षेत्र और रिटेलर श्रेणी इस स्कीम के लिए पात्र हैं। {cite}",
    },
    "R-104_SKU_NOT_ELIGIBLE": {
        Language.EN: "SKU {sku} is not in eligible circular SKUs ({eligible}). {cite}",
        Language.HI_LATN: "SKU {sku} circular ke eligible SKUs ({eligible}) mein nahi hai. {cite}",
        Language.HI_DEVA: "SKU {sku} सर्कुलर के पात्र SKUs ({eligible}) में शामिल नहीं है। {cite}",
    },
    "R-104_REGION_NOT_ELIGIBLE": {
        Language.EN: "Party region '{region}' is outside scheme regions ({regions}). {cite}",
        Language.HI_LATN: "Dukaan ka region '{region}' scheme regions ({regions}) mein nahi aata. {cite}",
        Language.HI_DEVA: "दुकान का क्षेत्र '{region}' स्कीम के क्षेत्रों ({regions}) में नहीं आता। {cite}",
    },
    "R-104_CLASS_NOT_ELIGIBLE": {
        Language.EN: "Retailer class '{class}' is outside scheme classes ({classes}). {cite}",
        Language.HI_LATN: "Retailer class '{class}' scheme classes ({classes}) mein nahi hai. {cite}",
        Language.HI_DEVA: "रिटेलर श्रेणी '{class}' स्कीम श्रेणियों ({classes}) में नहीं है। {cite}",
    },
    "R-101_PASS": {
        Language.EN: "Invoice dates fall inside scheme validity {valid_from} to {valid_to}. {cite}",
        Language.HI_LATN: "Invoice ki date scheme validity {valid_from} se {valid_to} ke beech hai. {cite}",
        Language.HI_DEVA: "इनवॉइस की तारीख स्कीम अवधि {valid_from} से {valid_to} के भीतर है। {cite}",
    },
    "R-101_DATE_EXPIRED": {
        Language.EN: "Invoice {invoice} is dated {invoice_date}, after circular valid_to {valid_to}. {cite}",
        Language.HI_LATN: "Invoice {invoice} ki date {invoice_date} scheme valid_to {valid_to} ke baad ki hai. {cite}",
        Language.HI_DEVA: "इनवॉइस {invoice} की तारीख {invoice_date} स्कीम की अंतिम तारीख {valid_to} के बाद की है। {cite}",
    },
    "R-101_NOT_STARTED": {
        Language.EN: "Invoice {invoice} is dated {invoice_date}, before circular valid_from {valid_from}. {cite}",
        Language.HI_LATN: "Invoice {invoice} ki date {invoice_date} scheme valid_from {valid_from} se pehle ki hai. {cite}",
        Language.HI_DEVA: "इनवॉइस {invoice} की तारीख {invoice_date} स्कीम शुरू होने ({valid_from}) से पहले की है। {cite}",
    },
    "R-101_CLAIM_LATE": {
        Language.EN: "Claim received on {received_on} exceeds claim deadline {claim_deadline}. {cite}",
        Language.HI_LATN: "Claim {received_on} ko aaya, jo deadline {claim_deadline} ke baad hai. {cite}",
        Language.HI_DEVA: "क्लेम {received_on} को प्राप्त हुआ, जो अंतिम तिथि {claim_deadline} के बाद है। {cite}",
    },
    "R-101_NO_INVOICE_IN_WINDOW": {
        Language.EN: "No ERP invoice exists inside scheme validity {valid_from} to {valid_to}. {cite}",
        Language.HI_LATN: "Scheme validity {valid_from} se {valid_to} ke beech koi ERP invoice nahi mila. {cite}",
        Language.HI_DEVA: "स्कीम अवधि {valid_from} से {valid_to} के बीच कोई ERP इनवॉइस नहीं मिला। {cite}",
    },
    "R-103_PASS": {
        Language.EN: "Checked {lines} invoice lines: no prior settlement or duplicate live claim ({checked}).",
        Language.HI_LATN: "{lines} invoice lines check ki gayi: pehle se credit ya duplicate claim nahi hai ({checked}).",
        Language.HI_DEVA: "{lines} इनवॉइस लाइनों की जांच हुई: पहले से कोई क्रेडिट या डुप्लीकेट क्लेम नहीं है ({checked})।",
    },
    "R-103_DUPLICATE_CLAIM": {
        Language.EN: "Invoice {invoice} is already held under live claim {claim_id}. {cite}",
        Language.HI_LATN: "Invoice {invoice} par pehle se live claim {claim_id} chal raha hai. {cite}",
        Language.HI_DEVA: "इनवॉइस {invoice} पर पहले से लाइव क्लेम {claim_id} दर्ज है। {cite}",
    },
    "R-103_ALREADY_CREDITED": {
        Language.EN: "Invoice {invoice} has already been settled by a previous credit note. {cite}",
        Language.HI_LATN: "Invoice {invoice} par credit note pehle hi jaari ho chuka hai. {cite}",
        Language.HI_DEVA: "इनवॉइस {invoice} पर पहले ही क्रेडिट नोट जारी किया जा चुका है। {cite}",
    },
    "R-105_PASS": {
        Language.EN: "Reconciled {eligible} eligible cases against {invoiced} invoiced cases ({available} available; lines: {lines}).",
        Language.HI_LATN: "Invoiced {invoiced} peti mein se {eligible} peti reconcile hui ({available} available; lines: {lines}).",
        Language.HI_DEVA: "इनवॉइस की गई {invoiced} पेटी में से {eligible} पेटी सत्यापित हुई ({available} उपलब्ध; लाइनें: {lines})।",
    },
    "R-105_OVER_CLAIM": {
        Language.EN: "Claimed {claimed} cases exceeds {available} available ({invoiced} invoiced, {already_claimed} prior, {credited} credited); {eligible} eligible and {excess} excess held. {cite}",
        Language.HI_LATN: "{claimed} peti maangi gayi jabki sirf {available} available hain ({invoiced} invoiced); {eligible} eligible hain aur {excess} hold par hain. {cite}",
        Language.HI_DEVA: "{claimed} पेटी मांगी गई जबकि केवल {available} उपलब्ध हैं ({invoiced} इनवॉइस); {eligible} पात्र हैं और {excess} रोकी गई हैं। {cite}",
    },
    "R-105_NOTHING_AVAILABLE": {
        Language.EN: "Claimed {claimed} cases has 0 available balance ({invoiced} invoiced, {already_claimed} claimed, {credited} credited). {cite}",
        Language.HI_LATN: "Claimed {claimed} peti ke liye 0 available quantity bachi hai ({invoiced} invoiced). {cite}",
        Language.HI_DEVA: "मांगी गई {claimed} पेटी के लिए 0 उपलब्ध मात्रा बची है ({invoiced} इनवॉइस)। {cite}",
    },
    "R-105_INVOICE_NOT_IN_LEDGER": {
        Language.EN: "Referenced invoices ({invoices}) were not found in the distributor ERP ledger.",
        Language.HI_LATN: "Bheje gaye invoices ({invoices}) distributor ERP ledger mein nahi mile.",
        Language.HI_DEVA: "दिए गए इनवॉइस ({invoices}) डिस्ट्रीब्यूटर ERP लेजर में नहीं मिले।",
    },
    "R-102_PASS": {
        Language.EN: "{basis} slab applied for {qty} cases (cumulative {cumulative_qty}) at {rate}/case net after {already_entitled} prior = {amount}. {cite}",
        Language.HI_LATN: "{qty} peti (kul {cumulative_qty}) par {basis} rate {rate}/peti se net entitlement {amount} bana (pehle ka {already_entitled}). {cite}",
        Language.HI_DEVA: "{qty} पेटी (कुल {cumulative_qty}) पर {basis} दर {rate}/पेटी से शुद्ध राशि {amount} बनी (पूर्व {already_entitled})। {cite}",
    },
    "R-102_BELOW_MIN_SLAB": {
        Language.EN: "Cumulative {cumulative_qty} cases is below minimum circular slab {first_slab_min} (short by {short_by} cases) -> {amount}. {cite}",
        Language.HI_LATN: "Kul {cumulative_qty} peti minimum slab {first_slab_min} se kam hain ({short_by} peti aur chahiye) -> {amount}. {cite}",
        Language.HI_DEVA: "कुल {cumulative_qty} पेटी न्यूनतम स्लैब {first_slab_min} से कम है ({short_by} पेटी और आवश्यक) -> {amount}। {cite}",
    },
    "R-102_NO_QUANTITY": {
        Language.EN: "0 eligible cases available to price under slab rules -> {amount}. {cite}",
        Language.HI_LATN: "0 eligible peti hone ke kaaran slab entitlement {amount} hai. {cite}",
        Language.HI_DEVA: "0 पात्र पेटी होने के कारण स्लैब राशि {amount} है। {cite}",
    },
    "R-102_TAX_UNCLEAR": {
        Language.EN: "Circular includes ambiguous tax clause requiring human review -> {amount}. {cite}",
        Language.HI_LATN: "Circular mein tax clause clear nahi hai, human review chahiye -> {amount}. {cite}",
        Language.HI_DEVA: "सर्कुलर में कर नियम स्पष्ट नहीं है, मानव समीक्षा आवश्यक है -> {amount}। {cite}",
    },
    "R-102_NEGATIVE_TRUE_UP": {
        Language.EN: "True-up calculation produced negative balance -> {amount}. {cite}",
        Language.HI_LATN: "True-up calculation negative aaya -> {amount}. {cite}",
        Language.HI_DEVA: "ट्रू-अप गणना ऋणात्मक आई -> {amount}। {cite}",
    },
}


def _render_rule(rule: RuleResult, used_lines: tuple[str, ...], lang: Language) -> str:
    tpl = _RULE_TEMPLATES.get(rule.code, {}).get(lang)
    if tpl is None:
        return f"{rule.rule_id} ({rule.code}): {rule.outcome.value}."
    ctx = {k: _fmt_val(v) for k, v in rule.params.items()}
    ctx["lines"] = ", ".join(used_lines) if used_lines else "none"
    ctx["cite"] = _quote_cite(rule.evidence)
    return tpl.format(**ctx).strip()


def _summary_text(
    *,
    lang: Language,
    scheme: Scheme,
    sku_label: str,
    dec: LineDecision,
    line_keys: tuple[str, ...],
) -> str:
    amt = fmt_inr(dec.amount)
    held = fmt_inr(dec.held_amount)
    lines_str = ", ".join(line_keys) if line_keys else "none"
    failing = ", ".join(r.code for r in dec.results if r.outcome is not Outcome.PASS) or "none"

    if dec.decision is LineDecisionKind.ELIGIBLE or (dec.amount > 0 and dec.excess_qty > 0):
        excess_note_en = (
            f" Excess {dec.excess_qty} cases ({held} potential) held for review."
            if dec.excess_qty > 0
            else ""
        )
        excess_note_latn = (
            f" Baaki {dec.excess_qty} peti ({held}) review ke liye hold par hain."
            if dec.excess_qty > 0
            else ""
        )
        excess_note_deva = (
            f" शेष {dec.excess_qty} पेटी ({held}) समीक्षा के लिए रोकी गई हैं।"
            if dec.excess_qty > 0
            else ""
        )
        if lang is Language.HI_LATN:
            return (
                f"{scheme.id} ({sku_label}): {dec.eligible_qty} peti ke liye {amt} payable hai "
                f"(ledger lines: {lines_str}).{excess_note_latn}"
            ).strip()
        if lang is Language.HI_DEVA:
            return (
                f"{scheme.id} ({sku_label}): {dec.eligible_qty} पेटी के लिए {amt} देय है "
                f"(लेजर लाइनें: {lines_str})।{excess_note_deva}"
            ).strip()
        return (
            f"{scheme.id} ({sku_label}): {amt} payable across {dec.eligible_qty} eligible cases "
            f"(ledger lines: {lines_str}).{excess_note_en}"
        ).strip()

    if dec.decision is LineDecisionKind.HOLD:
        if lang is Language.HI_LATN:
            return f"{scheme.id} ({sku_label}): claim review ke liye hold par hai ({failing}; held {held}; lines: {lines_str})."
        if lang is Language.HI_DEVA:
            return f"{scheme.id} ({sku_label}): क्लेम समीक्षा के लिए रोका गया है ({failing}; रोकी राशि {held}; लाइनें: {lines_str})।"
        return f"{scheme.id} ({sku_label}): held for review ({failing}; held amount {held}; lines: {lines_str})."

    if lang is Language.HI_LATN:
        return f"{scheme.id} ({sku_label}): koi payout nahi bana ({failing}; payable {amt})."
    if lang is Language.HI_DEVA:
        return f"{scheme.id} ({sku_label}): कोई राशि देय नहीं है ({failing}; देय {amt})।"
    return f"{scheme.id} ({sku_label}): no payout entitled ({failing}; payable {amt})."


def build_explanations(
    dec: LineDecision,
    scheme: Scheme,
    claim: Claim,
    *,
    lang: Language = Language.EN,
    sku_name: str = "",
) -> dict[str, Any]:
    """Build deterministic EN + sender-language rule & claim explanations for a dossier."""
    line = claim.lines[0]
    sku_label = f"{line.sku_code} ({sku_name})" if sku_name else line.sku_code
    line_keys = tuple(ln.key for ln in dec.used_lines)
    by_rule = []
    for r in dec.results:
        used_for_rule = line_keys if r.rule_id in ("R-101", "R-103", "R-105") else ()
        by_rule.append({
            "rule": r.rule_id,
            "code": r.code,
            "outcome": r.outcome.value,
            "en": _render_rule(r, used_for_rule, Language.EN),
            "localized": _render_rule(r, used_for_rule, lang),
            "quotes": [e.quote for e in r.evidence],
            "invoice_lines": list(used_for_rule),
        })

    return {
        "language": lang.value,
        "summary_en": _summary_text(lang=Language.EN, scheme=scheme, sku_label=sku_label, dec=dec, line_keys=line_keys),
        "summary_localized": _summary_text(lang=lang, scheme=scheme, sku_label=sku_label, dec=dec, line_keys=line_keys),
        "by_rule": by_rule,
    }
