"""Generate data/pii_lines.jsonl: FICTIONAL lines with gold PII spans.

Deterministic (seed 2026). Every identifier is synthetic. Emails use
example.com/example.in (reserved), phones use the +91 9xxxx range with random
digits, API keys follow public prefix shapes with random bodies.
Run: python3 gen_pii_data.py
"""
import json
import random
import string
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "lib"))
from indian_ids import fake_aadhaar, fake_pan, fake_gstin, verhoeff_check  # noqa: E402

rng = random.Random(2026)
OUT = Path(__file__).parent / "data" / "pii_lines.jsonl"


def rnd(n, chars=string.ascii_letters + string.digits):
    return "".join(rng.choice(chars) for _ in range(n))


def phone():
    return "+91 9" + "".join(str(rng.randint(0, 9)) for _ in range(4)) + " " + "".join(str(rng.randint(0, 9)) for _ in range(5))


def upi(name):
    return f"{name}@ok{rng.choice(['axis', 'hdfc', 'icici', 'sbi'])}"


def bad_aadhaar_like():
    while True:
        s = str(rng.randint(2, 9)) + "".join(str(rng.randint(0, 9)) for _ in range(11))
        if not verhoeff_check(s):
            return s


rows = []


def add(lang, template, ents, kind="positive"):
    """template uses {0},{1}.. ; ents = list of (label, value)."""
    text = template.format(*[v for _, v in ents])
    spans = []
    for label, v in ents:
        i = text.find(v)
        assert i >= 0
        spans.append({"label": label, "text": v, "start": i, "end": i + len(v)})
    rows.append({"id": f"p{len(rows) + 1:02d}", "lang": lang, "kind": kind, "text": text, "pii": spans})


A = lambda: ("aadhaar", fake_aadhaar(rng))
A_sp = lambda: ("aadhaar", " ".join([(x := fake_aadhaar(rng))[:4], x[4:8], x[8:]]))
P = lambda: ("pan", fake_pan(rng))
G = lambda: ("gstin", fake_gstin(rng))
PH = lambda: ("phone", phone())

# --- positives in log / app contexts (Track 2 flavour) ---
add("en", "INFO checkout user_aadhaar={0} status=ok", [A()])
add("en", "DEBUG kyc payload: {{'pan': '{0}', 'name': 'Test User'}}", [P()])
add("en", "WARN invoice.render gstin={0} buyer={1}", [G(), ("email", "accounts@example.com")])
add("en", "ERROR sms.send failed to={0} reason=DLT", [PH()])
add("en", "POST /pay upi_id={0} amount=2500", [("upi", upi("ravi.test"))])
add("en", "config loaded OPENAI_API_KEY={0}", [("api_key", "sk-" + rnd(40))])
add("en", "git diff: + AWS_ACCESS_KEY_ID={0}", [("api_key", "AKIA" + rnd(16, string.ascii_uppercase + string.digits))])
add("en", "Authorization: Bearer {0}", [("token", "eyJ" + rnd(20) + "." + rnd(30) + "." + rnd(20))])
add("en", "github token ghp_ leaked in CI log: {0}", [("token", "ghp_" + rnd(36))])
add("en", "user signup email={0} phone={1}", [("email", "priya.test@example.in"), PH()])
add("en", "Aadhaar spaced in OCR output: {0}", [A_sp()])
add("en", "trace span attrs: customer.pan={0} customer.aadhaar={1}", [P(), A()])
add("en", "analytics event identify(traits={{email: '{0}'}})", [("email", "rahul.qa@example.com")])
add("en", "Sentry breadcrumb: GET /users?mobile={0}", [PH()])
add("en", "bank refund to IFSC {0} account {1}", [("ifsc", "HDFC0001234"), ("bank_account", "50100" + "".join(str(rng.randint(0, 9)) for _ in range(9)))])
# --- positives in business chat (Track 1 flavour) ---
add("en", "Please update our GSTIN to {0} on the next invoice.", [G()])
add("hinglish", "Bhaiya payment {0} pe bhej do, GPay hai", [("upi", upi("sharmatraders"))])
add("hinglish", "Mera PAN {0} hai, TDS certificate pe yahi daalna", [P()])
add("hinglish", "Aadhaar number {0} hai, KYC ke liye", [A()])
add("hinglish", "Mera number {0} hai, call kar lena", [PH()])
add("hi", "मेरा पैन {0} है, कृपया बिल पर लिखें।", [P()])
add("hi", "आधार नंबर {0} है।", [A()])
add("hi", "जीएसटी नंबर {0} है।", [G()])
add("en", "Contact {0} at {1} for the ledger.", [("person", "Ramesh Gupta"), PH()])
add("hinglish", "Verma ji ka UPI {0} hai aur mobile {1}", [("upi", upi("verma.stores")), PH()])
add("en", "Customer {0}, PAN {1}, requests a refund.", [("person", "Anita Desai"), P()])
add("en", "Send the statement to {0}", [("email", "ledger@example.in")])
add("en", "Stripe test key in env: {0}", [("api_key", "sk_test_" + rnd(24))])
add("en", "Slack webhook leaked: https://hooks.slack.com/services/{0}", [("token", "T" + rnd(8, string.ascii_uppercase + string.digits) + "/B" + rnd(8, string.ascii_uppercase + string.digits) + "/" + rnd(24))])
add("hinglish", "GST wala number {0} hai, check kar lo", [G()])

# --- hard negatives: look like PII, are not ---
add("en", "Order ID {0} shipped from Bhiwandi warehouse", [("none", bad_aadhaar_like())], "negative")
add("en", "Tracking number {0} out for delivery", [("none", bad_aadhaar_like())], "negative")
add("en", "sha256 of the file: {0}", [("none", rnd(64, "0123456789abcdef"))], "negative")
add("en", "Build 2026.11.19.1042 passed on runner ubuntu-22.04", [], "negative")
add("en", "Invoice INV-2041 total Rs 54,000", [], "negative")
add("en", "UTR 432198765012 credited", [("none", "432198765012")], "negative")
add("en", "Product SKU ABCDE1234 restocked", [], "negative")
add("en", "Use the placeholder XXXX-XXXX-1234 in docs", [], "negative")
add("en", "Our support email domain is example.com", [], "negative")
add("en", "Run id 9876543210 finished in 42s", [], "negative")
add("hinglish", "80 peti aata Thursday tak bhej dena", [], "negative")
add("en", "version 2.32.3 of requests released", [], "negative")
add("en", "Redacted: aadhaar=[REDACTED] pan=[REDACTED]", [], "negative")
add("en", "Masked Aadhaar XXXX XXXX 4821 shown on the receipt", [], "negative")
add("en", "Pincode 400001, Mumbai", [], "negative")
add("en", "Hash of PAN (salted): {0}", [("none", rnd(40, "0123456789abcdef"))], "negative")
add("en", "Timestamp 1763550000123 in epoch ms", [], "negative")
add("en", "Call the toll-free helpline 1800 123 4567", [], "negative")

for r in rows:  # drop 'none' placeholders from gold
    r["pii"] = [s for s in r["pii"] if s["label"] != "none"]

OUT.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")
print(f"wrote {len(rows)} rows to {OUT} "
      f"({sum(r['kind'] == 'positive' for r in rows)} positive, {sum(r['kind'] == 'negative' for r in rows)} negative, "
      f"{sum(len(r['pii']) for r in rows)} gold spans)")
