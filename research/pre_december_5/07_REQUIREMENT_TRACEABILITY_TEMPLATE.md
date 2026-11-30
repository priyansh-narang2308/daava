# 07: Requirement Traceability Template

One table per chosen problem statement, kept current every day from Dec 5 to submission. Every official requirement and criterion gets a row. A row is not "done" without evidence a judge could check.

| Req ID | Official text (short quote) | Kind (MUST / scored / capability) | Weight | Design element that satisfies it | Test / evidence (file, command, metric) | Demo moment (timestamp in video) | Status (todo / built / verified) | Risk |
|---|---|---|---|---|---|---|---|---|
| R1 | | | | | | | | |

## Evidence standards
- **verified** = a command in the repo reproduces the claim, or a recorded run shows it. A metric needs its dataset size next to it.
- SIE use: name the model, the job, the measured gain over the deterministic baseline, and the cost per request (from `credits_debited`).
- If a requirement is met with mock data, say "mock" in the evidence column.

## Daily check (5 minutes)
1. Any MUST row not `built` by Day 4 → escalate and cut scope elsewhere.
2. Any scored row with weight ≥ 20% and no demo moment → add one.
3. Any claim in the README or deck without a row → remove the claim or add the row.

## Worked example row (illustrative format only, not a real requirement)
| R3 | "uses SIE for retrieval" | MUST | — | hybrid BM25 + bge-m3 with Qwen3-Reranker-4B | `eval/retrieval.py` → NDCG@5 vs BM25 on n queries | 01:40 | verified | cold start; pre-warm |
