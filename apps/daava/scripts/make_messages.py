"""DAAVA-019: hand-labelled inbound WhatsApp texts (English / Hinglish / Devanagari).

    cd apps/daava && uv run python scripts/make_messages.py

Writes data/messages/messages.jsonl. Everything is fictional (Kurkuri world, DEMO_CASES_SPEC.md).

How the labels were made: by hand, from the circular (SCH-KF-2026-11), the ledger
(ledger_2026-11.csv), the catalogue and RULES_SPEC.md, before and without running
any Daava matcher or model. Amounts are slab rate x eligible cases (flat basis):
20-49 → ₹15, 50-99 → ₹20, ≥100 → ₹25 per case. tests/test_message_fixtures.py
recomputes every amount label independently of the rules engine.

Label fields (expect):
  party       retailer id, or "ABSTAIN" when the sender cannot be identified and Daava must ask
  sku_text    what the TEXT alone supports: a SKU code, or "ABSTAIN" (Daava must not pick from text)
  options     when sku_text is ABSTAIN: the catalogue SKUs the text is torn between ([] = nothing fits)
  sku         final SKU after allowed non-text evidence (ledger tiebreak [ours]); null if Daava must ask
  qty         cases stated in the message; null when none is stated (Daava then claims what the ledger shows)
  status      PENDING_APPROVAL | ON_HOLD | NO_ENTITLEMENT | NEEDS_CLARIFICATION (any question back)
  amount      eligible ₹ as a string, "0" when nothing is payable, null when Daava must ask first

`group` ties templated variants to their hand-written base so the dev/test split
(scripts/make_manifest.py) never puts near-duplicates on both sides. Messages that
were used to hand-set the matching thresholds on 2026-12-01 (the demo cases) carry
tag `seen_during_tuning` and are forced into dev.
"""
from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data" / "messages" / "messages.jsonl"

P1, P2, P3, P4, P5 =(f"9198000001{i:02d}" for i in (1, 2, 3, 4, 5))
UNKNOWN = "919811111111"
CB2, CB7, CW6, CW12, MM15, MM40 = "KF-CB-200", "KF-CB-075", "KF-CW-060", "KF-CW-120", "KF-MM-150", "KF-MM-400"
A = "ABSTAIN"


def ok(party, sku, qty, amount, *, sku_text=None, options=(), status="PENDING_APPROVAL"):
    return dict(party=party, sku_text=sku_text or sku, options=list(options), sku=sku, qty=qty,
                status=status, amount=amount)


def ask(party, qty, *, options=(), sku_text=A, sku=None):
    return dict(party=party, sku_text=sku_text, options=list(options), sku=sku, qty=qty,
                status="NEEDS_CLARIFICATION", amount=None)


def fam_ledger(party, sku, options, qty, status):
    """Text names only the product family; the retailer's in-window invoices pick the pack [ours]."""
    return dict(party=party, sku_text=A, options=list(options), sku=sku, qty=qty, status=status, amount="0")


# 2026-12-01: these labels had followed a catalogue alias ("choco wafer", "masala munch", "namkeen")
# that sat on one pack although it names the whole family. The text never says which pack, so the
# text-only label is now ABSTAIN. Holdout-2 exposed this (docs/evals/MATCHING_ABLATION.md §3–4).
RELABEL = "relabelled_2026-12-01_family_alias"


def zero(party, sku, qty, status, **kw):
    return dict(party=party, sku_text=kw.get("sku_text", sku), options=[], sku=sku, qty=qty, status=status,
                amount="0")


# (language, sender phone, text, expect, tags)
HAND = [
    # ---------------------------------------------------------------- English
    ("en", P1, "Hi, this is Sharma Kirana. Please raise the winter scheme claim for 60 cases of Crunchy Bites 200g.",
     ok("R-01", CB2, 60, "1200"), ["exact_alias"]),
    ("en", P2, "Gupta General Store here. We took 35 cases of the big Crunchy Bites pack in November, please file the scheme claim.",
     ok("R-02", CB2, 35, "525"), ["paraphrase"]),
    ("en", P3, "Claim for Verma Provision: 40 cases crunchy bites, the small 75 g one.",
     ok("R-03", CB7, 40, "600"), ["paraphrase"]),
    ("en", P3, "Verma ji here, please claim 40 cases of crunchy bites.",
     ask("R-03", 40, options=[CB2, CB7]), ["ambiguous_size", "both_bought"]),
    ("en", P4, "Agarwal Traders: file the claim for 30 cases Crunchy Bites 200g, invoice NTL/26-27/1185.",
     zero("R-04", CB2, 30, "ON_HOLD"), ["already_credited", "invoice_ref"]),
    ("en", P5, "Jain Super Bazaar - please file the Kurkuri scheme for all our Crunchy Bites 200g purchases this month.",
     ok("R-05", CB2, None, "45000"), ["no_qty", "senior"]),
    ("en", P1, "Sharma Kirana: 80 cases crunchy bites 200g for the winter scheme please.",
     ok("R-01", CB2, 80, "1200"), ["over_claim"]),
    ("en", P1, "Please claim 30 cases of Masala Munch for Sharma Kirana.",
     fam_ledger("R-01", MM15, [MM15, MM40], 30, "NO_ENTITLEMENT"), ["sku_not_eligible", "ledger_tiebreak", RELABEL]),
    ("en", P3, "Verma Provision, 10 cases of crunchy bites 200g, scheme claim.",
     zero("R-03", CB2, 10, "NO_ENTITLEMENT"), ["below_min_slab"]),
    ("en", P2, "Gupta General: 25 cases of choco wafer for the winter scheme.",
     ask("R-02", 25, options=[CW6, CW12]), ["family_name_only", RELABEL]),
    ("en", UNKNOWN, "Hello, please file a claim for 60 cases of crunchy bites 200g.",
     ask("ABSTAIN", 60, sku_text=CB2, sku=CB2), ["unknown_sender"]),
    ("en", UNKNOWN, "This is Sharma Kirana Store on my son's phone. 60 cases of Crunchy Bites 200g for the scheme.",
     ok("R-01", CB2, 60, "1200"), ["party_by_text"]),
    ("en", P4, "Please file a claim for Tasty Rings, 20 cases.",
     ask("R-04", 20, options=[]), ["out_of_catalogue"]),
    ("en", P1, "Sharma Kirana here, need the scheme claim for our biscuits, 60 cases.",
     ok("R-01", CB2, 60, "1200", sku_text=A, options=[CB2, CB7]), ["ambiguous_size", "ledger_tiebreak"]),
    ("en", P5, "Jain Super Bazaar: claim 100 cases chocolate wafer.",
     ask("R-05", 100, options=[CW6, CW12]), ["family_name_only", "no_invoice", RELABEL]),
    ("en", P4, "Please file the Kurkuri winter scheme claim for 50 cases of Crunchy Bites 75g, invoice NTL/26-27/1290.",
     zero("R-04", CB7, 50, "ON_HOLD"), ["outside_window", "invoice_ref", "seen_during_tuning"]),
    # ---------------------------------------------------------------- Hinglish (Latin script)
    ("hi-Latn", P1, "Namaste bhaiya, Sharma Kirana se. November mein crunchy bites bada pack 60 peti liya tha, "
                    "winter scheme ka claim bana do.",
     ok("R-01", CB2, 60, "1200"), ["exact_alias", "seen_during_tuning"]),
    ("hi-Latn", P1, "sharma kirana se, crunchy bites bada pack ka claim daal do",
     ok("R-01", CB2, None, "1200"), ["no_qty"]),
    ("hi-Latn", P1, "bhaiya 40 peti bade wale crunchy ka scheme laga do",
     ok("R-01", CB2, 40, "600"), ["under_claim"]),
    ("hi-Latn", P2, "gupta ji ki dukaan se, crunchy bites 200g paintees peti",
     ok("R-02", CB2, 35, "525"), ["number_word"]),
    ("hi-Latn", P3, "Verma ji ka crunchy bites wala claim daal do, 40 peti.",
     ask("R-03", 40, options=[CB2, CB7]), ["ambiguous_size", "both_bought", "seen_during_tuning"]),
    ("hi-Latn", P3, "verma provision, chhote wale crunchy 40 peti ka claim",
     ok("R-03", CB7, 40, "600"), ["exact_alias"]),
    ("hi-Latn", P3, "verma ji, wafer ka claim karna hai 20 peti",
     ask("R-03", 20, options=[CW6, CW12]), ["ambiguous_size"]),
    ("hi-Latn", P5, "jain bazaar ka pura mahine ka crunchy bites bada pack claim bana do",
     ok("R-05", CB2, None, "45000"), ["no_qty", "senior"]),
    ("hi-Latn", P4, "agarwal ji bol raha hoon, crunchy bites 200g 30 peti ka claim, bill no NTL/26-27/1185",
     zero("R-04", CB2, 30, "ON_HOLD"), ["already_credited", "invoice_ref"]),
    ("hi-Latn", P1, "namkeen 30 peti ka scheme claim bhi daal do",
     fam_ledger("R-01", MM15, [MM15, MM40], 30, "NO_ENTITLEMENT"), ["sku_not_eligible", "ledger_tiebreak", RELABEL]),
    ("hi-Latn", P2, "gupta general, choco wafer 25 peti scheme mein daalo",
     ask("R-02", 25, options=[CW6, CW12]), ["family_name_only", RELABEL]),
    ("hi-Latn", UNKNOWN, "bhai crunchy bites bada pack 60 peti ka claim kar do",
     ask("ABSTAIN", 60, sku_text=CB2, sku=CB2), ["unknown_sender"]),
    ("hi-Latn", P3, "verma ji, 200 wala crunchy bites 40 peti",
     ok("R-03", CB2, 40, "600"), ["colloquial_size"]),
    ("hi-Latn", P1, "sharma ji ki dukaan, kurkuri ka maal 60 peti claim karo",
     ask("R-01", 60, options=[]), ["no_product"]),
    ("hi-Latn", P1, "sharma kirana, crunchy bites bada pack saath peti",
     ok("R-01", CB2, 60, "1200"), ["number_word"]),
    ("hi-Latn", P5, "jain super bazaar: masala munch bada 50 peti",
     zero("R-05", MM40, 50, "NO_ENTITLEMENT"), ["sku_not_eligible", "no_invoice"]),
    # ---------------------------------------------------------------- Hindi (Devanagari)
    ("hi-Deva", P2, "गुप्ता जी की दुकान से बोल रहे हैं। बड़े वाले क्रंची बाइट्स की पैंतीस पेटी का स्कीम क्लेम डाल दीजिए।",
     ok("R-02", CB2, 35, "525"), ["paraphrase", "number_word", "seen_during_tuning"]),
    ("hi-Deva", P1, "शर्मा किराना से, क्रंची बाइट्स बड़ा पैक ६० पेटी का क्लेम बना दो",
     ok("R-01", CB2, 60, "1200"), ["exact_alias", "devanagari_digits"]),
    ("hi-Deva", P1, "शर्मा जी की दुकान, क्रंची बाइट्स बड़ा पैक साठ पेटी",
     ok("R-01", CB2, 60, "1200"), ["number_word"]),
    ("hi-Deva", P3, "वर्मा जी का क्रंची बाइट्स वाला क्लेम डाल दो, चालीस पेटी",
     ask("R-03", 40, options=[CB2, CB7]), ["ambiguous_size", "both_bought"]),
    ("hi-Deva", P3, "वर्मा प्रोविज़न, क्रंची बाइट्स छोटा पैक ४० पेटी",
     ok("R-03", CB7, 40, "600"), ["exact_alias", "devanagari_digits"]),
    ("hi-Deva", P3, "वर्मा जी, छोटे वाले क्रंची बिस्किट चालीस पेटी का स्कीम",
     ok("R-03", CB7, 40, "600"), ["paraphrase", "number_word"]),
    ("hi-Deva", P5, "जैन सुपर बाज़ार, इस महीने के सारे क्रंची बाइट्स बड़ा पैक का क्लेम",
     ok("R-05", CB2, None, "45000"), ["no_qty", "senior"]),
    ("hi-Deva", P1, "मसाला मंच नमकीन ३० पेटी का क्लेम",
     fam_ledger("R-01", MM15, [MM15, MM40], 30, "NO_ENTITLEMENT"), ["sku_not_eligible", "ledger_tiebreak", RELABEL]),
    ("hi-Deva", P2, "गुप्ता जी, चॉको वेफर पच्चीस पेटी",
     ask("R-02", 25, options=[CW6, CW12]), ["family_name_only", RELABEL]),
    ("hi-Deva", P4, "अग्रवाल ट्रेडर्स, क्रंची बाइट्स बड़ा पैक तीस पेटी, बिल NTL/26-27/1185",
     zero("R-04", CB2, 30, "ON_HOLD"), ["already_credited", "invoice_ref"]),
    ("hi-Deva", UNKNOWN, "क्रंची बाइट्स बड़ा पैक साठ पेटी का क्लेम कर दो",
     ask("ABSTAIN", 60, sku_text=CB2, sku=CB2), ["unknown_sender"]),
    ("hi-Deva", P3, "वर्मा जी, वेफर बीस पेटी",
     ask("R-03", 20, options=[CW6, CW12]), ["ambiguous_size"]),
    ("hi-Deva", P1, "शर्मा किराना, बिस्किट साठ पेटी का स्कीम लगा दो",
     ok("R-01", CB2, 60, "1200", sku_text=A, options=[CB2, CB7]), ["ambiguous_size", "ledger_tiebreak"]),
    ("hi-Deva", P4, "अग्रवाल जी, क्रंची बाइट्स छोटा पैक पचास पेटी, बिल NTL/26-27/1290",
     zero("R-04", CB7, 50, "ON_HOLD"), ["outside_window", "invoice_ref"]),
    ("hi-Deva", P1, "शर्मा किराना से, बड़े वाले क्रंची अस्सी पेटी",
     ok("R-01", CB2, 80, "1200"), ["over_claim", "paraphrase"]),
    ("hi-Deva", P3, "वर्मा जी, क्रंची बाइट्स बड़ा पैक दस पेटी",
     zero("R-03", CB2, 10, "NO_ENTITLEMENT"), ["below_min_slab"]),
]

# Templated variants: same label, different surface (greeting / politeness / word order).
# Keyed by the index of the hand-written base above.
VARIANTS = {
    1: "Good morning! Gupta General here - 35 cases big pack Crunchy Bites bought in Nov, scheme claim please.",
    6: "Sharma Kirana. Crunchy Bites 200g, 80 cases. Winter scheme claim.",
    18: "bhaiya bade wale crunchy 40 peti, scheme laga dena please",
    22: "verma ji yahan, 20 peti wafer ka scheme claim",
    37: "वर्मा जी यहाँ से, छोटे वाले क्रंची बिस्किट की चालीस पेटी स्कीम में डाल दो",
    44: "नमस्ते, शर्मा किराना से। बिस्किट की साठ पेटी का स्कीम क्लेम लगा दीजिए",
}


def build() -> list[dict]:
    rows = []
    for i, (lang, phone, text, exp, tags) in enumerate(HAND):
        rows.append(dict(group=f"G{i + 1:03d}", origin="hand", language=lang, sender=phone, text=text,
                         ambiguous=exp["status"] == "NEEDS_CLARIFICATION" or exp["sku_text"] == A,
                         expect=exp, tags=tags))
    for base, text in VARIANTS.items():
        b = rows[base]
        tags = [t for t in b["tags"] if t != "seen_during_tuning"] + ["template_variant"]
        rows.append({**b, "origin": f"template:{b['group']}", "text": text, "tags": tags})
    for n, r in enumerate(rows, 1):
        r["id"] = f"MSG-{n:03d}"
    return [{k: r[k] for k in ("id", "group", "origin", "language", "sender", "text", "ambiguous", "expect", "tags")}
            for r in rows]


def main() -> int:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    rows = build()
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows), encoding="utf-8")
    print(f"wrote {len(rows)} messages to {OUT.relative_to(OUT.parents[2])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
