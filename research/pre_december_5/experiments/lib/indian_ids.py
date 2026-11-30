"""Checksum helpers for FICTIONAL Indian identifiers used in test data.

Every value produced here is synthetic. Valid checksums only mean the string
has the right *shape*; it does not correspond to any real person or business.
"""
import random
import re

# ---------- Verhoeff (Aadhaar uses it for the 12th digit) ----------
_D = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
    [2, 3, 4, 0, 1, 7, 8, 9, 5, 6], [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
    [4, 0, 1, 2, 3, 9, 5, 6, 7, 8], [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
    [6, 5, 9, 8, 7, 1, 0, 4, 3, 2], [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
    [8, 7, 6, 5, 9, 3, 2, 1, 0, 4], [9, 8, 7, 6, 5, 4, 3, 2, 1, 0]]
_P = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
    [5, 8, 0, 3, 7, 9, 6, 1, 4, 2], [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
    [9, 4, 5, 3, 1, 2, 6, 8, 7, 0], [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
    [2, 7, 9, 3, 8, 0, 6, 4, 1, 5], [7, 0, 4, 6, 9, 1, 3, 2, 5, 8]]
_INV = [0, 4, 3, 2, 1, 5, 6, 7, 8, 9]


def verhoeff_check(num: str) -> bool:
    c = 0
    for i, ch in enumerate(reversed(num)):
        c = _D[c][_P[i % 8][int(ch)]]
    return c == 0


def verhoeff_digit(num: str) -> str:
    c = 0
    for i, ch in enumerate(reversed(num)):
        c = _D[c][_P[(i + 1) % 8][int(ch)]]
    return str(_INV[c])


def fake_aadhaar(rng: random.Random) -> str:
    body = str(rng.randint(2, 9)) + "".join(str(rng.randint(0, 9)) for _ in range(10))
    return body + verhoeff_digit(body)


def is_aadhaar(s: str) -> bool:
    d = re.sub(r"[\s-]", "", s)
    return len(d) == 12 and d.isdigit() and d[0] not in "01" and verhoeff_check(d)


# ---------- PAN: AAAAA9999A, 4th char = holder type ----------
PAN_RE = re.compile(r"\b[A-Z]{3}[ABCFGHLJPT][A-Z]\d{4}[A-Z]\b")


def fake_pan(rng: random.Random, kind: str = "P") -> str:
    L = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    return ("".join(rng.choice(L) for _ in range(3)) + kind + rng.choice(L)
            + "".join(str(rng.randint(0, 9)) for _ in range(4)) + rng.choice(L))


# ---------- GSTIN: 2-digit state + PAN + entity + 'Z' + mod-36 check ----------
_CS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def gstin_check_char(first14: str) -> str:
    total = 0
    for i, ch in enumerate(first14):
        v = _CS.index(ch) * (2 if i % 2 else 1)
        total += v // 36 + v % 36
    return _CS[(36 - total % 36) % 36]


def fake_gstin(rng: random.Random) -> str:
    state = f"{rng.randint(1, 37):02d}"
    first14 = state + fake_pan(rng, "C") + str(rng.randint(1, 9)) + "Z"
    return first14 + gstin_check_char(first14)


GSTIN_RE = re.compile(r"\b\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b")


def is_gstin(s: str) -> bool:
    return bool(GSTIN_RE.fullmatch(s)) and gstin_check_char(s[:14]) == s[14]
