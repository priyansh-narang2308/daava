"""Reproducible official-rubric scoring for Dec 5 (protocol 08, Step 5).

    python3 score_official.py scores.json

scores.json:
{
  "criteria": {"Innovation": 25, "Technical": 25, ...},     # verbatim names; weights from official text,
                                                           # or null for every one -> equal weights (stated in output)
  "shapes": {
    "S1 name": {"scores": {"Innovation": 4, ...}, "reasons": {"Innovation": "row R3: ...", ...},
                "evidence_E": 2, "demo_clarity": 4, "skill_fit": 3}
  }
}
Scores are 1-5. Every score needs a reason (the script refuses otherwise). Tie = within 5% of top;
tie-break by evidence_E, then demo_clarity, then skill_fit (protocol 08).
"""
import json
import sys


def main(path):
    d = json.load(open(path, encoding="utf-8"))
    crit = d["criteria"]
    if all(v is None for v in crit.values()):
        w = {k: 1 for k in crit}
        print("NOTE: official criteria are unweighted -> equal weights used.")
    elif any(v is None for v in crit.values()):
        sys.exit("ERROR: some criteria weighted, some not. Ask organizers; do not guess.")
    else:
        w = crit
    errs = []
    for name, s in d["shapes"].items():
        for c in crit:
            v = s["scores"].get(c)
            if not isinstance(v, (int, float)) or not 1 <= v <= 5:
                errs.append(f"{name}: score for '{c}' missing or not 1-5")
            if not str(s.get("reasons", {}).get(c, "")).strip():
                errs.append(f"{name}: no reason for '{c}'")
    if errs:
        sys.exit("ERROR:\n" + "\n".join(errs))
    tot = {n: sum(s["scores"][c] * w[c] for c in crit) / (5 * sum(w.values())) * 100 for n, s in d["shapes"].items()}
    ranked = sorted(tot, key=lambda n: -tot[n])
    top = tot[ranked[0]]
    tied = [n for n in ranked if tot[n] >= top * 0.95]
    if len(tied) > 1:
        key = lambda n: tuple(-d["shapes"][n].get(k, 0) for k in ("evidence_E", "demo_clarity", "skill_fit"))
        tied.sort(key=key)
        ranked = tied + [n for n in ranked if n not in tied]
    print("| rank | shape | score /100 | " + " | ".join(f"{c} (w{w[c]})" for c in crit) + " |")
    print("|---|---|---|" + "---|" * len(crit))
    for i, n in enumerate(ranked, 1):
        flag = " (tie band)" if n in tied and len(tied) > 1 else ""
        print(f"| {i} | {n}{flag} | {tot[n]:.1f} | " + " | ".join(str(d['shapes'][n]['scores'][c]) for c in crit) + " |")
    # sensitivity: does the winner survive +-10 points on any single weight?
    flips = []
    for c in crit:
        for delta in (-10, 10):
            w2 = {**w, c: max(0, w[c] + delta)}
            if sum(w2.values()) == 0:
                continue
            t2 = {n: sum(s["scores"][k] * w2[k] for k in crit) / (5 * sum(w2.values())) for n, s in d["shapes"].items()}
            win = max(t2, key=t2.get)
            if win != ranked[0]:
                flips.append(f"{c}{delta:+d} -> {win}")
    print("\nSensitivity (±10 on one weight): " + ("winner stable" if not flips else "; ".join(flips)))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "scores.json")
