"""Deterministic India-specific helpers: the verifier layer. No models, no network.

IDs:      is_aadhaar, is_gstin, is_pan, is_ifsc, is_upi, is_indian_mobile
PII:      find_pii(text) -> spans, redact(text) -> (text, spans)   (regex + checksum)
Numbers:  parse_amount("2.5 lakh") -> 250000.0, fmt_inr(1234567) -> "₹12,34,567"
Dates:    resolve_date("next Friday", ref) -> date
Script:   script_of(text) -> "devanagari" | "latin" | "mixed"; to_ascii_digits()

Measured in Phase 3 (research/pre_december_5/02): regex+checksum PII F1 0.959 on 48 fictional
lines; checksums removed 3 of 4 false alarms. Tiny set: a starting point, not a guarantee.
"""
from __future__ import annotations

import datetime as dt
import re

# ------------------------------------------------------------------ checksums
_D = [[0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 2, 3, 4, 0, 6, 7, 8, 9, 5], [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
      [3, 4, 0, 1, 2, 8, 9, 5, 6, 7], [4, 0, 1, 2, 3, 9, 5, 6, 7, 8], [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
      [6, 5, 9, 8, 7, 1, 0, 4, 3, 2], [7, 6, 5, 9, 8, 2, 1, 0, 4, 3], [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
      [9, 8, 7, 6, 5, 4, 3, 2, 1, 0]]
_P = [[0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 5, 7, 6, 2, 8, 3, 0, 9, 4], [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
      [8, 9, 1, 6, 0, 4, 3, 5, 2, 7], [9, 4, 5, 3, 1, 2, 6, 8, 7, 0], [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
      [2, 7, 9, 3, 8, 0, 6, 4, 1, 5], [7, 0, 4, 6, 9, 1, 3, 2, 5, 8]]
_INV = [0, 4, 3, 2, 1, 5, 6, 7, 8, 9]
_CS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def verhoeff_ok(num: str) -> bool:
    c = 0
    for i, ch in enumerate(reversed(num)):
        c = _D[c][_P[i % 8][int(ch)]]
    return c == 0


def verhoeff_digit(num: str) -> str:
    c = 0
    for i, ch in enumerate(reversed(num)):
        c = _D[c][_P[(i + 1) % 8][int(ch)]]
    return str(_INV[c])


def gstin_check_char(first14: str) -> str:
    total = 0
    for i, ch in enumerate(first14):
        v = _CS.index(ch) * (2 if i % 2 else 1)
        total += v // 36 + v % 36
    return _CS[(36 - total % 36) % 36]


PAN_RE = re.compile(r"[A-Z]{3}[ABCFGHLJPT][A-Z]\d{4}[A-Z]")
GSTIN_RE = re.compile(r"\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]")
IFSC_RE = re.compile(r"[A-Z]{4}0[A-Z0-9]{6}")


def is_aadhaar(s: str) -> bool:
    d = re.sub(r"[\s-]", "", s)
    return len(d) == 12 and d.isdigit() and d[0] not in "01" and verhoeff_ok(d)


def is_pan(s: str) -> bool:
    return bool(PAN_RE.fullmatch(s.strip()))


def is_gstin(s: str) -> bool:
    s = s.strip()
    return bool(GSTIN_RE.fullmatch(s)) and 1 <= int(s[:2]) <= 38 and gstin_check_char(s[:14]) == s[14]


def is_ifsc(s: str) -> bool:
    return bool(IFSC_RE.fullmatch(s.strip()))


def is_upi(s: str) -> bool:
    return bool(re.fullmatch(r"[\w.-]{2,256}@[A-Za-z]{2,64}", s.strip()))


def is_indian_mobile(s: str) -> bool:
    d = re.sub(r"[\s-]", "", s)
    d = d[3:] if d.startswith("+91") else d[1:] if d.startswith("0") and len(d) == 11 else d
    return len(d) == 10 and d.isdigit() and d[0] in "6789"


# ------------------------------------------------------------------ PII
PII_PATTERNS = {
    "aadhaar": re.compile(r"(?<!\d)[2-9]\d{3}[\s-]?\d{4}[\s-]?\d{4}(?!\d)"),
    "gstin": re.compile(r"\b" + GSTIN_RE.pattern + r"\b"),
    "pan": re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"),
    "upi": re.compile(r"\b[\w.-]+@(?:ok\w+|ybl|paytm|upi|ibl|axl|apl|icici|sbi|hdfcbank)\b"),
    "email": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b"),
    "phone": re.compile(r"(?:\+91[\s-]?)?(?<!\d)[6-9]\d{4}[\s-]?\d{5}(?!\d)"),
    "ifsc": re.compile(r"\b" + IFSC_RE.pattern + r"\b"),
    "api_key": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}|\bsk_(?:test|live)_[A-Za-z0-9]{16,}|\bAKIA[A-Z0-9]{16}\b|\bghp_[A-Za-z0-9]{36}\b"),
    "jwt": re.compile(r"\beyJ[\w-]+\.[\w-]+\.[\w-]+"),
}
_VALIDATE = {"aadhaar": is_aadhaar, "gstin": is_gstin}


def find_pii(text: str, checksum: bool = True) -> list[dict]:
    """Return non-overlapping spans [{label, text, start, end}], longest/earliest wins."""
    cands = []
    for label, rx in PII_PATTERNS.items():
        for m in rx.finditer(text):
            if checksum and label in _VALIDATE and not _VALIDATE[label](m.group(0)):
                continue
            cands.append({"label": label, "text": m.group(0), "start": m.start(), "end": m.end()})
    prio = list(PII_PATTERNS)
    cands.sort(key=lambda c: (c["start"], -(c["end"] - c["start"]), prio.index(c["label"])))
    out, last = [], -1
    for c in cands:
        if c["start"] >= last:
            out.append(c)
            last = c["end"]
    return out


def redact(text: str, spans: list[dict] | None = None) -> tuple[str, list[dict]]:
    spans = find_pii(text) if spans is None else spans
    out = text
    for s in sorted(spans, key=lambda s: -s["start"]):
        out = out[:s["start"]] + f"[{s['label'].upper()}]" + out[s["end"]:]
    return out, spans


# ------------------------------------------------------------------ numbers
_DEV = str.maketrans("०१२३४५६७८९", "0123456789")
_WORDNUM = {"dhai": 2.5, "dedh": 1.5, "sava": 1.25, "saade teen": 3.5, "saade do": 2.5, "paune do": 1.75}
_MULT = {"hazaar": 1e3, "hazar": 1e3, "thousand": 1e3, "k": 1e3, "lakh": 1e5, "lakhs": 1e5, "lac": 1e5, "l": 1e5,
         "crore": 1e7, "crores": 1e7, "cr": 1e7, "million": 1e6, "mn": 1e6}


def to_ascii_digits(s: str) -> str:
    return s.translate(_DEV)


def parse_amount(s: str) -> float | None:
    """'₹2,50,000' / '2.5 lakh' / 'dhai lakh' / '25k' / '1 lakh 20 hazaar' / '३००० रुपये' -> float."""
    t = to_ascii_digits(s).lower().replace("₹", " ").replace("rs.", " ").replace("rs", " ").replace("inr", " ")
    t = re.sub(r"rupees?|रुपये|rupaye", " ", t).strip()
    m = re.fullmatch(r"(\d[\d,]*(?:\.\d+)?)\s*lakh\s+(\d[\d,]*)\s*(?:hazaar|hazar|thousand)", t)
    if m:
        return float(m.group(1).replace(",", "")) * 1e5 + float(m.group(2).replace(",", "")) * 1e3
    for w, v in _WORDNUM.items():
        m = re.fullmatch(rf"{w}\s+({'|'.join(_MULT)})", t)
        if m:
            return v * _MULT[m.group(1)]
    m = re.fullmatch(r"(\d[\d,]*(?:\.\d+)?)\s*(" + "|".join(sorted(_MULT, key=len, reverse=True)) + r")?\.?", t)
    if not m:
        return None
    return float(m.group(1).replace(",", "")) * (_MULT[m.group(2)] if m.group(2) else 1)


def fmt_inr(x: float, symbol: bool = True) -> str:
    """Indian digit grouping: 1234567.5 -> ₹12,34,567.50"""
    neg, x = x < 0, abs(x)
    whole, frac = f"{x:.2f}".split(".")
    head, tail = whole[:-3], whole[-3:]
    head = re.sub(r"(\d)(?=(\d{2})+$)", r"\1,", head)
    s = (head + "," + tail if head else tail) + ("" if frac == "00" else "." + frac)
    return ("-" if neg else "") + ("₹" if symbol else "") + s


# ------------------------------------------------------------------ dates
_WEEK = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6,
         "somvar": 0, "mangalvar": 1, "budhvar": 2, "guruvar": 3, "shukravar": 4, "shanivar": 5, "ravivar": 6,
         "सोमवार": 0, "मंगलवार": 1, "बुधवार": 2, "गुरुवार": 3, "शुक्रवार": 4, "शनिवार": 5, "रविवार": 6}
_MON = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def resolve_date(s: str, ref: dt.date, past: bool = False) -> dt.date | None:
    """Resolve one date phrase relative to ref. 'kal' is ambiguous (yesterday/tomorrow): pass past=True
    when the sentence is about something already done. Returns None when unsure; never guesses wildly."""
    t = to_ascii_digits(s).lower().strip()
    if m := re.fullmatch(r"(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})", t):          # Indian order: DD/MM/YYYY
        y = int(m.group(3)) + (2000 if len(m.group(3)) == 2 else 0)
        return dt.date(y, int(m.group(2)), int(m.group(1)))
    if m := re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", t):
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    if m := re.fullmatch(r"(\d{1,2})(?:st|nd|rd|th)?\s+([a-z]{3})[a-z]*\.?(?:\s+(\d{4}))?", t):
        if m.group(2) in _MON:
            return dt.date(int(m.group(3) or ref.year), _MON[m.group(2)], int(m.group(1)))
    if m := re.fullmatch(r"(\d{1,2})\s*(?:tarikh|tareekh|तारीख)", t):
        return ref.replace(day=int(m.group(1)))
    if t in ("today", "aaj", "आज"):
        return ref
    if t in ("yesterday",):
        return ref - dt.timedelta(days=1)
    if t in ("tomorrow",):
        return ref + dt.timedelta(days=1)
    if t in ("kal", "कल"):
        return ref + dt.timedelta(days=-1 if past else 1)
    if t in ("parson", "parso", "परसों"):
        return ref + dt.timedelta(days=-2 if past else 2)
    if m := re.fullmatch(r"(next |agle |this |is )?(\w+)", t):
        if m.group(2) in _WEEK:
            delta = (_WEEK[m.group(2)] - ref.weekday()) % 7 or 7
            if m.group(1) in ("next ", "agle ") and delta <= 6 - ref.weekday():
                delta += 7
            return ref + dt.timedelta(days=delta)
    if t in ("month end", "mahine ke end", "end of month"):
        nxt = (ref.replace(day=28) + dt.timedelta(days=4))
        return nxt - dt.timedelta(days=nxt.day)
    return None


# ------------------------------------------------------------------ script
def script_of(text: str) -> str:
    dev = len(re.findall(r"[ऀ-ॿ]", text))
    lat = len(re.findall(r"[A-Za-z]", text))
    if dev and lat:
        return "mixed"
    return "devanagari" if dev else "latin"
