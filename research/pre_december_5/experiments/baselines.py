"""Deterministic, zero-cost baselines. No network, no API keys.

  retrieval : exact token-overlap and BM25 (k1=1.5, b=0.75) over data/retrieval_*.jsonl
  extraction: regex/rule extractor for amounts, dates, refs, quantities, message type
  pii       : regex-only and regex+checksum detectors over data/pii_lines.jsonl

Writes results/baseline_*.json (+ per-item CSV). Every number in those files is
computed by this script on this small fictional dataset; it is NOT a general
benchmark. Run: python3 baselines.py
"""
import csv
import datetime as dt
import json
import math
import re
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE / "lib"))
from indian_ids import is_aadhaar, is_gstin  # noqa: E402

DATA, RES = HERE / "data", HERE / "results"
RES.mkdir(exist_ok=True)
REF_DATE = dt.date(2026, 11, 10)  # Tuesday; all relative dates in gold use this


def jl(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def dump(name, obj):
    (RES / name).write_text(json.dumps(obj, indent=2, ensure_ascii=False))


# ======================= retrieval metrics (shared with runner) =======================
def recall_at(ranked, rel, k=5):
    r = {d for d, g in rel.items() if g > 0}
    return len(r & set(ranked[:k])) / len(r)


def mrr(ranked, rel):
    for i, d in enumerate(ranked, 1):
        if rel.get(d, 0) > 0:
            return 1 / i
    return 0.0


def ndcg_at(ranked, rel, k=5):
    dcg = sum((2 ** rel.get(d, 0) - 1) / math.log2(i + 1) for i, d in enumerate(ranked[:k], 1))
    ideal = sorted(rel.values(), reverse=True)[:k]
    idcg = sum((2 ** g - 1) / math.log2(i + 1) for i, g in enumerate(ideal, 1))
    return dcg / idcg if idcg else 0.0


def summarize(per_q, queries):
    out = {}
    groups = {"all": [q["id"] for q in queries]}
    for q in queries:
        groups.setdefault(q["lang"], []).append(q["id"])
    for g, ids in groups.items():
        rows = [per_q[i] for i in ids]
        out[g] = {m: round(sum(r[m] for r in rows) / len(rows), 3) for m in ("recall@5", "mrr", "ndcg@5")}
        out[g]["n"] = len(rows)
    return out


TOK = re.compile(r"\w+", re.UNICODE)


def toks(s):
    return [t.lower() for t in TOK.findall(s)]


def run_retrieval():
    docs, queries = jl(DATA / "retrieval_corpus.jsonl"), jl(DATA / "retrieval_queries.jsonl")
    dt_ = {d["id"]: toks(d["text"]) for d in docs}
    N, avgdl = len(docs), sum(map(len, dt_.values())) / len(docs)
    df = Counter(t for ts in dt_.values() for t in set(ts))

    def bm25(q):
        qt = toks(q)
        sc = {}
        for did, ts in dt_.items():
            tf, s = Counter(ts), 0.0
            for t in qt:
                if t in tf:
                    idf = math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5))
                    s += idf * tf[t] * 2.5 / (tf[t] + 1.5 * (1 - 0.75 + 0.75 * len(ts) / avgdl))
            sc[did] = s
        return sc

    def exact(q):
        qt = set(toks(q))
        return {did: len(qt & set(ts)) for did, ts in dt_.items()}

    results, csv_rows = {}, []
    for name, fn in (("exact_overlap", exact), ("bm25", bm25)):
        per_q, t0 = {}, time.perf_counter()
        for q in queries:
            sc = fn(q["text"])
            ranked = sorted(sc, key=lambda d: (-sc[d], d))  # ties broken by id: deterministic
            nz = sum(1 for v in sc.values() if v > 0)
            per_q[q["id"]] = {"recall@5": recall_at(ranked, q["rel"]), "mrr": mrr(ranked, q["rel"]),
                              "ndcg@5": ndcg_at(ranked, q["rel"]), "top5": ranked[:5], "nonzero_docs": nz}
            csv_rows.append([name, q["id"], q["lang"], q["text"], *[round(per_q[q["id"]][m], 3) for m in ("recall@5", "mrr", "ndcg@5")], " ".join(ranked[:5]), nz])
        ms = (time.perf_counter() - t0) * 1000 / len(queries)
        results[name] = {"summary": summarize(per_q, queries), "per_query": per_q, "ms_per_query": round(ms, 3)}
    dump("baseline_retrieval.json", {"dataset": {"docs": len(docs), "queries": len(queries)}, "methods": results,
                                     "note": "Ties at score 0 are ranked by doc id, so queries with no lexical overlap get an arbitrary ranking."})
    with open(RES / "baseline_retrieval.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["method", "qid", "lang", "query", "recall@5", "mrr", "ndcg@5", "top5", "nonzero_docs"])
        w.writerows(csv_rows)
    return {k: v["summary"] for k, v in results.items()}


# ======================= rule-based extraction baseline =======================
DEV = str.maketrans("०१२३४५६७८९", "0123456789")
WORDNUM = {"dhai": 2.5, "dedh": 1.5, "saade teen": 3.5, "saade do": 2.5, "paune do": 1.75}
MULT = {"hazaar": 1e3, "hazar": 1e3, "k": 1e3, "lakh": 1e5, "l": 1e5, "lac": 1e5}
WEEKDAYS = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6,
            "सोमवार": 0, "मंगलवार": 1, "बुधवार": 2, "गुरुवार": 3, "शुक्रवार": 4, "शनिवार": 5, "रविवार": 6}
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
QTY_UNITS = r"(cartons?|peti|पेटी|boxes|box|bags?)"
REF_RE = re.compile(r"\b(?:INV|CN|DC)-\d+\b|\bUTR\s+(\d{12})\b|\b(N\d{12})\b")


def num(s):
    return float(s.translate(DEV).replace(",", ""))


def extract_rules(text):
    t = text.translate(DEV)
    low = t.lower()
    refs = []
    for m in REF_RE.finditer(t):
        refs.append(m.group(1) or m.group(2) or m.group(0))
    masked = REF_RE.sub(" ", t)
    # quantities
    qty = [{"value": int(num(m.group(1)))} for m in re.finditer(r"(\d+)\s*" + QTY_UNITS, masked, re.I)]
    masked_q = re.sub(r"\d+\s*" + QTY_UNITS, " ", masked, flags=re.I)
    # dates (explicit)
    dates = []
    for m in re.finditer(r"\b(\d{1,2})\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w*(?:\s+(\d{4}))?", masked_q, re.I):
        dates.append(dt.date(int(m.group(3) or REF_DATE.year), MONTHS[m.group(2).lower()], int(m.group(1))))
    for m in re.finditer(r"\b(\d{2})/(\d{2})/(\d{4})\b", masked_q):
        dates.append(dt.date(int(m.group(3)), int(m.group(2)), int(m.group(1))))
    for m in re.finditer(r"\b(\d{1,2})\s+tarikh", masked_q, re.I):
        dates.append(REF_DATE.replace(day=int(m.group(1))))
    if not dates:
        for w, wd in WEEKDAYS.items():
            if w in low:
                delta = (wd - REF_DATE.weekday()) % 7 or 7
                if "next " + w in low:
                    delta = delta if delta > 6 - REF_DATE.weekday() else delta + 7
                dates.append(REF_DATE + dt.timedelta(days=delta))
                break
    if not dates:
        past = bool(re.search(r"\b(diya|kiya|ne|bheja|sent|received|yesterday)\b", low))
        if re.search(r"\bkal\b", low) or "yesterday" in low:
            dates.append(REF_DATE + dt.timedelta(days=-1 if past else 1))
        elif "परसों" in t or re.search(r"\bparson\b", low):
            dates.append(REF_DATE + dt.timedelta(days=2))
        elif re.search(r"month end|mahine ke end", low):
            dates.append(dt.date(2026, 11, 30))
        elif re.search(r"agle mahine|next month", low):
            dates.append(dt.date(2026, 12, 1))
    masked_d = re.sub(r"\b\d{1,2}\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w*(\s+\d{4})?|\b\d{2}/\d{2}/\d{4}\b|\b\d{1,2}\s+tarikh", " ", masked_q, flags=re.I)
    # amounts
    amts = []
    lowm = masked_d.lower()
    for w, v in WORDNUM.items():
        m = re.search(rf"\b{w}\s+(lakh|hazaar|hazar)\b", lowm)
        if m:
            amts.append(v * MULT[m.group(1)])
            lowm = lowm.replace(m.group(0), " ")
    for m in re.finditer(r"(\d+)\s+lakh\s+(\d+)\s+(hazaar|hazar)", lowm):
        amts.append(num(m.group(1)) * 1e5 + num(m.group(2)) * 1e3)
    lowm = re.sub(r"(\d+)\s+lakh\s+(\d+)\s+(hazaar|hazar)", " ", lowm)
    for m in re.finditer(r"(\d[\d,]*(?:\.\d+)?)\s*(hazaar|hazar|lakh|lac|k|l)\b", lowm):
        amts.append(num(m.group(1)) * MULT[m.group(2)])
    lowm = re.sub(r"(\d[\d,]*(?:\.\d+)?)\s*(hazaar|hazar|lakh|lac|k|l)\b", " ", lowm)
    for m in re.finditer(r"(?:rs\.?|₹|inr)\s*(\d[\d,]*(?:\.\d+)?)", lowm):
        amts.append(num(m.group(1)))
    lowm = re.sub(r"(?:rs\.?|₹|inr)\s*(\d[\d,]*(?:\.\d+)?)", " ", lowm)
    for m in re.finditer(r"(?<![\w.%-])(\d{1,3}(?:,\d{2,3})+|\d{3,})(?![\w.%])", lowm):  # bare numbers >= 100
        amts.append(num(m.group(1)))
    # message type (keyword rules)
    if re.search(r"tooti|damaged|galat|kam hai|less than|extra aa|dispute|तय हुई|लगाया|405", low):
        typ = "dispute"
    elif re.search(r"\b(rate|discount|bhada|udhaar|adjust)\b", low) and not re.search(r"\bpay\b|bhej raha", low):
        typ = "price_talk"
    elif re.search(r"kar denge|will pay|promised|dalwa|clear kar|bhej raha|dekhte hain|आ जाएगा|tak kar", low):
        typ = "promise_to_pay"
    elif re.search(r"received|kar diya|kiya hai|sent by|paid|upi", low):
        typ = "payment_claim"
    elif re.search(r"send|bhej|order|भेज", low):
        typ = "order"
    else:
        typ = "other"
    return {"type": typ, "amounts": sorted(int(a) for a in amts), "dates": sorted(d.isoformat() for d in dates),
            "refs": sorted(refs), "quantities": sorted(q["value"] for q in qty)}


def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return {"precision": round(p, 3), "recall": round(r, 3), "f1": round(2 * p * r / (p + r), 3) if p + r else 0.0, "tp": tp, "fp": fp, "fn": fn}


def multiset_counts(pred, gold):
    pc, gc = Counter(pred), Counter(gold)
    tp = sum((pc & gc).values())
    return tp, sum(pc.values()) - tp, sum(gc.values()) - tp


def score_extraction(gold_rows, pred_by_id):
    fields = ("amounts", "dates", "refs", "quantities")
    agg = {f: [0, 0, 0] for f in fields}
    exact = {f: 0 for f in fields}
    type_ok, by_lang = 0, {}
    per = []
    for g in gold_rows:
        p = pred_by_id[g["id"]]
        gq = {"amounts": sorted(g["amounts"]), "dates": sorted(g["dates"]), "refs": sorted(g["refs"]),
              "quantities": sorted(q["value"] for q in g["quantities"])}
        row = {"id": g["id"], "lang": g["lang"], "type_gold": g["type"], "type_pred": p["type"]}
        for f in fields:
            tp, fp, fn = multiset_counts([str(x) for x in p[f]], [str(x) for x in gq[f]])
            for i, v in enumerate((tp, fp, fn)):
                agg[f][i] += v
            ok = sorted(map(str, p[f])) == sorted(map(str, gq[f]))
            exact[f] += ok
            row[f + "_exact"] = ok
            row[f + "_pred"], row[f + "_gold"] = p[f], gq[f]
        t_ok = p["type"] == g["type"]
        type_ok += t_ok
        bl = by_lang.setdefault(g["lang"], {"n": 0, "type_ok": 0, "amounts_exact": 0, "dates_exact": 0})
        bl["n"] += 1
        bl["type_ok"] += t_ok
        bl["amounts_exact"] += row["amounts_exact"]
        bl["dates_exact"] += row["dates_exact"]
        per.append(row)
    n = len(gold_rows)
    return {"n": n, "field_prf": {f: prf(*agg[f]) for f in fields},
            "line_exact_accuracy": {f: round(exact[f] / n, 3) for f in fields},
            "type_accuracy": round(type_ok / n, 3), "by_lang": by_lang}, per


def run_extraction():
    gold = jl(DATA / "extraction_gold.jsonl")
    t0 = time.perf_counter()
    preds = {g["id"]: extract_rules(g["text"]) for g in gold}
    ms = (time.perf_counter() - t0) * 1000 / len(gold)
    summ, per = score_extraction(gold, preds)
    summ["ms_per_line"] = round(ms, 3)
    summ["not_covered"] = ["parties (names/orgs)", "technical entities", "commitment flag", "ambiguity flag"]
    summ["caveat"] = "DEV SET: rules were written while reading these 40 lines, so this is an optimistic upper bound."
    held = jl(DATA / "extraction_heldout.jsonl")
    h_summ, h_per = score_extraction(held, {g["id"]: extract_rules(g["text"]) for g in held})
    h_summ["caveat"] = "HELD-OUT: 16 lines written after the rules were frozen; scored once, rules not tuned on them."
    dump("baseline_extraction.json", {"reference_date": REF_DATE.isoformat(), "dev": {"summary": summ, "per_line": per},
                                      "heldout": {"summary": h_summ, "per_line": h_per}})
    return {"dev": summ, "heldout": h_summ}


# ======================= PII baseline =======================
PII_PATTERNS = {
    "aadhaar": re.compile(r"(?<!\d)[2-9]\d{3}\s?\d{4}\s?\d{4}(?!\d)"),
    "pan": re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"),
    "gstin": re.compile(r"\b\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b"),
    "email": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b"),
    "upi": re.compile(r"\b[\w.-]+@(?:ok\w+|ybl|paytm|upi|ibl|axl)\b"),
    "phone": re.compile(r"(?:\+91[\s-]?)?(?<!\d)[6-9]\d{4}\s?\d{5}(?!\d)"),
    "ifsc": re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b"),
    "bank_account": re.compile(r"(?<=account )\d{9,18}\b"),
    "api_key": re.compile(r"\bsk-[A-Za-z0-9]{20,}|\bsk_(?:test|live)_[A-Za-z0-9]{16,}|\bAKIA[A-Z0-9]{16}\b"),
    "token": re.compile(r"\bghp_[A-Za-z0-9]{36}\b|\beyJ[\w-]+\.[\w-]+\.[\w-]+|T[A-Z0-9]{8}/B[A-Z0-9]{8}/[A-Za-z0-9]{24}"),
}


def detect_pii(text, checksum):
    found = []
    for label, rx in PII_PATTERNS.items():
        for m in rx.finditer(text):
            v = m.group(0)
            if label == "pan" and re.fullmatch(r"\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]", text[max(0, m.start() - 2):m.end() + 3]):
                continue  # PAN embedded inside a GSTIN
            if checksum and label == "aadhaar" and not is_aadhaar(v):
                continue
            if checksum and label == "gstin" and not is_gstin(v):
                continue
            found.append({"label": label, "text": v.strip()})
    # an email-looking UPI handle (x@okaxis) is reported once, as upi
    upis = {f["text"] for f in found if f["label"] == "upi"}
    return [f for f in found if not (f["label"] == "email" and f["text"] in upis)]


def run_pii():
    rows = jl(DATA / "pii_lines.jsonl")
    out = {}
    for variant, ck in (("regex_only", False), ("regex_plus_checksum", True)):
        tp = fp = fn = 0
        tp_any = 0
        neg_fp_lines, per_label = 0, {}
        per = []
        t0 = time.perf_counter()
        for r in rows:
            pred = detect_pii(r["text"], ck)
            gold = [{"label": s["label"], "text": s["text"]} for s in r["pii"]]
            gk, pk = Counter((g["label"], g["text"]) for g in gold), Counter((p["label"], p["text"]) for p in pred)
            t = sum((gk & pk).values())
            tp, fp, fn = tp + t, fp + sum(pk.values()) - t, fn + sum(gk.values()) - t
            tp_any += sum((Counter(g["text"] for g in gold) & Counter(p["text"] for p in pred)).values())
            if r["kind"] == "negative" and pred:
                neg_fp_lines += 1
            for g in gold:
                d = per_label.setdefault(g["label"], {"gold": 0, "found": 0})
                d["gold"] += 1
                d["found"] += (g["label"], g["text"]) in pk
            per.append({"id": r["id"], "kind": r["kind"], "gold": gold, "pred": pred})
        ms = (time.perf_counter() - t0) * 1000 / len(rows)
        n_neg = sum(r["kind"] == "negative" for r in rows)
        out[variant] = {"strict_label_and_text": prf(tp, fp, fn),
                        "text_only_recall": round(tp_any / (tp + fn), 3),
                        "negative_lines_with_false_alarm": f"{neg_fp_lines}/{n_neg}",
                        "per_label_recall": {k: f"{v['found']}/{v['gold']}" for k, v in sorted(per_label.items())},
                        "ms_per_line": round(ms, 4), "per_line": per}
    dump("baseline_pii.json", {"dataset": {"lines": len(rows)}, "variants": out,
                               "note": "person names are not detectable by regex; they count as misses (fn) by design."})
    return {k: {kk: vv for kk, vv in v.items() if kk != "per_line"} for k, v in out.items()}


if __name__ == "__main__":
    summary = {"generated": dt.datetime.now().isoformat(timespec="seconds"),
               "retrieval": run_retrieval(), "extraction": run_extraction(), "pii": run_pii()}
    dump("baseline_summary.json", summary)
    print(json.dumps(summary, indent=1, ensure_ascii=False))
