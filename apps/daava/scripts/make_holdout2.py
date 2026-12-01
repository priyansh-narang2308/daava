"""Blind held-out sets (holdout2, holdout3): paraphrase-heavy messages written blind to the alias list.

    ollama serve   (local, free)
    cd apps/daava && uv run python scripts/make_holdout2.py --generate [--name holdout3 --seed-base 5000]
    (a person reviews data/<name>/raw.jsonl and writes labels.json by hand)
    cd apps/daava && uv run python scripts/make_holdout2.py --freeze [--name holdout3]

holdout2: seeds 1000+, scored once 2026-12-01 (before the family-alias fix).
holdout3: seeds 5000+, written after that fix to re-measure it cleanly. Same writer
and scenarios, so the two sets are correlated in style; they are not independent samples.

Why: the first test split was written by the same author as the catalogue aliases,
which flatters exact-alias matching. Here the writer is a local open model
(Ollama gemma4:e2b, seeded, temperature fixed) that is shown only the product's
display name and a plain description of the pack, never data/catalogs/skus.csv
aliases. The scenario is only a prompt: the gold label is assigned afterwards by
reading what the message actually says (labels.json, with a note when the text
deviates from the scenario).

Limits: model-written text is not real retailer language; n is small; fictional.
This set is scored once (evals/matching_ablation.py --holdout2) and never used for tuning.
"""
from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
OUT = DATA / "holdout2"   # overridden by --name
MODEL = "gemma4:e2b"
OLLAMA = "http://127.0.0.1:11434/api/generate"

LANG = {
    "en": "Indian English, informal, like a WhatsApp text",
    "hi-Latn": "Hinglish: Hindi words written in Latin (Roman) script, informal WhatsApp style",
    "hi-Deva": "Hindi in Devanagari script, informal WhatsApp style",
}

# (scenario id, intended SKU or ABSTAIN, product description shown to the writer)
SCENARIOS = [
    ("cb-big", "KF-CB-200", "Crunchy Bites biscuits by Kurkuri, the LARGER of its two packs. Do not write any weight "
                            "or number for the pack; describe which pack it is in your own words."),
    ("cb-small", "KF-CB-075", "Crunchy Bites biscuits by Kurkuri, the SMALLER of its two packs. Do not write any weight "
                              "or number for the pack; describe which pack it is in your own words."),
    ("cb-200g", "KF-CB-200", "Crunchy Bites biscuits by Kurkuri, the 200 gram pack. Mention the weight."),
    ("cb-nosize", "ABSTAIN", "Crunchy Bites biscuits by Kurkuri. Do NOT say which pack or size."),
    ("cw-big", "KF-CW-120", "Choco Creme Wafer by Kurkuri, the LARGER family-size pack. Do not write any weight or "
                            "number for the pack; describe it in your own words."),
    ("cw-small", "KF-CW-060", "Choco Creme Wafer by Kurkuri, the regular SMALL pack. Do not write any weight or "
                              "number for the pack; describe it in your own words."),
    ("cw-nosize", "ABSTAIN", "Choco Creme Wafer by Kurkuri. Do NOT say which pack or size."),
    ("mm-big", "KF-MM-400", "Masala Munch namkeen by Kurkuri, the LARGER pack. Do not write any weight or number for "
                            "the pack; describe it in your own words."),
    ("mm-small", "KF-MM-150", "Masala Munch namkeen by Kurkuri, the SMALLER pack. Do not write any weight or number for "
                              "the pack; describe it in your own words."),
    ("mm-nosize", "ABSTAIN", "Masala Munch namkeen by Kurkuri. Do NOT say which pack or size."),
    ("brand-only", "ABSTAIN", "some Kurkuri products. Do NOT name any specific product."),
    ("other", "ABSTAIN", "a snack called Spicy Rings (not a Kurkuri product)."),
    ("cb-big-typo", "KF-CB-200", "Crunchy Bites biscuits, the LARGER pack. Type quickly with spelling mistakes in the "
                                 "product name. Do not write any weight or number for the pack."),
]
QTY = [35, 40, 60, 25, 50, 30, 45, 20, 55, 70, 80, 65, 90]

PROMPT = """Write ONE WhatsApp message from the owner of a small Indian grocery shop to their distributor's salesman,
asking him to file this month's trade-scheme claim.
Language: {lang}.
Product: {product}
Quantity: {qty} cases (cartons).
Output only the message text, one or two sentences, no quotes, no explanation."""


def generate(seed_base: int = 1000) -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for si, (sid, intended, product) in enumerate(SCENARIOS):
        for li, (lang, desc) in enumerate(LANG.items()):
            seed = seed_base + si * 10 + li
            body = json.dumps({"model": MODEL, "prompt": PROMPT.format(lang=desc, product=product, qty=QTY[si]),
                               "stream": False, "think": False,
                               "options": {"seed": seed, "temperature": 0.8, "num_predict": 120}}).encode()
            req = urllib.request.Request(OLLAMA, data=body, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=180) as r:
                text = json.loads(r.read())["response"].strip().strip('"').strip()
            rows.append({"key": f"{sid}/{lang}", "scenario": sid, "intended": intended, "language": lang,
                         "qty": QTY[si], "seed": seed, "writer": MODEL, "text": text})
            print(rows[-1]["key"], "|", text)
    (OUT / "raw.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return 0


def freeze() -> int:
    """Join raw texts with the hand labels; drop rows marked unusable. Order and ids are stable."""
    raw = [json.loads(line) for line in (OUT / "raw.jsonl").read_text(encoding="utf-8").splitlines()]
    labels = json.loads((OUT / "labels.json").read_text(encoding="utf-8"))
    rows = []
    for r in raw:
        lab = labels[r["key"]]
        if lab.get("drop"):
            continue
        rows.append({"id": f"H{OUT.name[-1]}-{len(rows) + 1:03d}", "key": r["key"], "language": lab.get("language", r["language"]),
                     "text": r["text"],
                     "writer": r["writer"], "seed": r["seed"],
                     "expect": {"sku_text": lab["sku_text"], "options": lab.get("options", [])},
                     "note": lab.get("note", "")})
    (OUT / "messages.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n"
                                                for r in rows), encoding="utf-8")
    print(f"froze {len(rows)} messages ({len(raw) - len(rows)} dropped)")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--generate", action="store_true")
    ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--name", default="holdout2")
    ap.add_argument("--seed-base", type=int, default=1000)
    a = ap.parse_args()
    OUT = DATA / a.name
    raise SystemExit(generate(a.seed_base) if a.generate else freeze() if a.freeze else ap.print_help() or 1)
