"""Deterministic field extraction for claim messages (part of DAAVA-039/045).

Quantities and language are rules, not models: numbers must be exact, and a
wrong guess costs money. SIE GLiNER (zero-shot spans) supplies the shop name and
product phrase as extra query windows for the matchers; see pipeline.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from kit.india import script_of, to_ascii_digits

from ..models.message import Language

# Hindi / Hinglish number words seen in claim messages. Extend with real data; never guess.
NUMBER_WORDS = {
    "ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "paanch": 5, "panch": 5, "chhe": 6, "saat": 7, "aath": 8,
    "nau": 9, "das": 10, "bees": 20, "pachees": 25, "pachchees": 25, "tees": 30, "paintees": 35, "pentees": 35,
    "chalees": 40, "chaalees": 40, "chalis": 40, "paintalis": 45, "pachaas": 50, "pachas": 50, "saath": 60,
    "sattar": 70, "assi": 80, "nabbe": 90, "sau": 100,
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6, "सात": 7, "आठ": 8, "नौ": 9, "दस": 10,
    "बीस": 20, "पच्चीस": 25, "तीस": 30, "पैंतीस": 35, "चालीस": 40, "पैंतालीस": 45, "पचास": 50, "साठ": 60,
    "सत्तर": 70, "अस्सी": 80, "नब्बे": 90, "सौ": 100,
}
CASE_WORDS = r"(?:peti|petti|cases?|cartons?|ctns?|box(?:es)?|पेटी|पेटियां|केस)"
_QTY = re.compile(rf"(?<![\wऀ-ॿ])([0-9][0-9,]*|[\wऀ-ॿ]+)\s+{CASE_WORDS}(?![\wऀ-ॿ])",
                  re.IGNORECASE)
HINGLISH_MARKERS = {"bhaiya", "bhai", "ji", "ka", "ki", "ke", "mein", "se", "liya", "tha", "do", "daal", "bana",
                    "wala", "wale", "peti", "kar", "hai", "dukaan", "chhota", "bada"}


@dataclass(frozen=True)
class QuantityMention:
    cases: int
    quote: str


def find_quantities(text: str) -> list[QuantityMention]:
    out = []
    for m in _QTY.finditer(text):
        raw = to_ascii_digits(m.group(1)).replace(",", "").lower()
        n = int(raw) if raw.isdigit() else NUMBER_WORDS.get(m.group(1).lower()) or NUMBER_WORDS.get(m.group(1))
        if n:
            out.append(QuantityMention(n, m.group(0)))
    return out


def detect_language(text: str) -> Language:
    script = script_of(text)
    if script in ("devanagari", "mixed"):
        return Language.HI_DEVA
    words = set(re.findall(r"[a-z]+", text.lower()))
    return Language.HI_LATN if len(words & HINGLISH_MARKERS) >= 2 else Language.EN
