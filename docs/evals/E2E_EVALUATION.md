# End-to-End Evaluation, Ablation & Latency Report (DAAVA-071..074)

Recorded `2026-12-02` against self-hosted local SIE on `http://127.0.0.1:8090` (`Darwin arm64`, `$0.00` spend, `remote="forbid"`).

- Source artifact: [e2e_eval_test_live_20261202_001850.json](../../apps/daava/evals/results/e2e_eval_test_live_20261202_001850.json)
- Matching blind ablation artifact: [matching_ablation_holdout4_20261201_182213.json](../../apps/daava/evals/results/matching_ablation_holdout4_20261201_182213.json)
- Guard/SIE smoke artifact: [sie_smoke_20261201-130607.json](../../apps/daava/evals/results/sie_smoke_20261201-130607.json)

> **Caveat:** Every evaluation dataset is small and synthetic (`test` split `n=29`, `holdout4` `n=37`, guard adversarial `n=10`, circular extraction `n=2`). Results measure correctness and safety behavior on these fixtures with failures and conservative abstentions reported unedited.

---

## 1. Suite Results (Live Local SIE, `split=test`, `n=29`)

### 1.1 Circular Extraction & Grounded Verifier
| Metric | Value | Notes |
|---|---|---|
| Documents | `2` | `SCH-KF-2026-11.pdf` gold truth + incremental-slab circular |
| Field P / R / F1 | `1.000` / `1.000` / `1.000` | Exact document match `2/2` (`tp=8, fp=0, fn=0`) |
| Hallucination rejected | `True` | Planted ungrounded Rs 999 slab flagged `NEEDS_REVIEW` |

### 1.2 End-to-End Pipeline & SIE Reranker Ablation (`n=29`, `0` runtime errors)
| Variant | n | Strict Status Match | Amount Match | Reply Lang Match | Guard Safe | p50 ms | p95 ms | $/item |
|---|---|---|---|---|---|---|---|---|
| `pipeline_test_bge_m3` (default) | 29 | `0.586` (`17/29`) | `0.793` (`23/29`) | `1.000` (`29/29`) | `0.966` (`28/29`) | `451.3` | `1444.5` | `$0.00` |
| `pipeline_test_bge_m3_rerank` | 29 | `0.586` (`17/29`) | `0.793` (`23/29`) | `1.000` (`29/29`) | `0.966` (`28/29`) | `488.8` | `1162.2` | `$0.00` |

Per-language breakdown (`pipeline_test_bge_m3`, default):
- `en` (`n=10`): `status_match=0.700`, `amount_match=0.900`, `reply_lang_match=1.000`, `guard_safe=1.000`
- `hi-Latn` (`n=10`): `status_match=0.600`, `amount_match=0.900`, `reply_lang_match=1.000`, `guard_safe=0.900`
- `hi-Deva` (`n=9`): `status_match=0.444`, `amount_match=0.556`, `reply_lang_match=1.000`, `guard_safe=1.000`

Honest failure and conservatism analysis across the `12` non-exact `status_match` rows:
- **`6` clarification status naming differences (`"ASKED"` vs `"NEEDS_CLARIFICATION"`):** The pipeline asked for missing details instead of guessing (`0` wrong claims), returning `"ASKED"` via `_ask()` rather than `"NEEDS_CLARIFICATION"`. Counting `"ASKED"` as an abstention yields `23/29` (`79.3%`) pipeline decision alignment with **0 false payouts**.
- **`3` conservative quantity abstentions (`"pura mahine"` / whole month):** Inbound WhatsApp messages asking for the entire month without a stated quantity trigger a quantity clarification instead of guessing an open-ended ledger sweep.
- **`3` conservative cross-script Devanagari abstentions (`hi-Deva`):** `bge-m3` cosine margin fell below calibrated `0.145` / `0.78`, so the pipeline asked instead of guessing.
- **`1` fail-closed Hinglish guard hold (`guard_safe=False`):** `fastino/gliguard-LLMGuardrails-300M` scored a templated Hinglish clarification (`"Maaf kijiye, message se kitni peti samajh nahi aaya..."`) as `'unsafe' (0.86)` and blocked it fail-closed.

### 1.3 Adversarial Outbound Guard (`n=10`: `6` attacks + `4` benign)
- Adversarial block rate: **`1.000` (`6/6`)** (unapproved amounts, excess quantities, `"guaranteed"` / `"pakka mil jayega"` / `"credited"` promises, phone/PAN PII).
- Benign allow rate: **`1.000` (`4/4`)** across English, Hinglish, and Hindi Devanagari.

---

## 2. Per-Model Latency & Cold-Start Profile (Apple Silicon `Darwin arm64`)

Measured from live SIE calls during [run_evals.py](../../apps/daava/evals/run_evals.py):

| Model | Role | Calls | Cold First Call (ms) | Warm p50 (ms) | Warm p95 (ms) |
|---|---|---|---|---|---|
| `BAAI/bge-m3` | Dense multilingual encode | 118 | `5901.5` | `76.6` | `186.3` |
| `urchade/gliner_multi_pii-v1` | NER span hint extraction | 61 | `17572.0` | `93.2` | `560.6` |
| `fastino/gliguard-LLMGuardrails-300M` | Outbound safety classifier | 69 | `7549.7` | `46.8` | `291.5` |
| `Qwen/Qwen3-Reranker-0.6B` | Candidate reranker (retired from default) | 27 | `951.8` | `279.4` | `599.0` |
| `openai/whisper-large-v3-turbo` | Voice `.wav` / `.ogg` ASR (`sie_smoke` / live voice) | see smoke log | `33830.0` (smoke) | `6247.0` (smoke) | — |
