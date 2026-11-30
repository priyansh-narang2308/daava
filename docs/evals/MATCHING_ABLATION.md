# SKU matching: dev calibration and held-out ablation (DAAVA-051, DAAVA-052)

Fictional Kurkuri data, local SIE on Apple MPS, $0. **Small n: dev 25 messages, test 29
(23 answerable, 6 must-ask; template variants are not independent).** These numbers show
direction on this fixture set, not general accuracy.

Gold label: `expect.sku_text`, which is what the message text alone supports (a SKU, or "ask").
A **wrong** result is a confident match on the wrong SKU. That is the failure that pays the
wrong product, so the selection rule minimises it first.

## 1. Calibration on dev (`scripts/calibrate_abstention.py`)

Evidence: `apps/daava/evals/results/calibration_dev_20261201_030232.json` (E).

Selection rule, fixed before results: fewest wrong, then most correct, then the most
conservative setting.

| variant (dev, n=25, 20 answerable) | chosen | correct | wrong | abstain recall |
|---|---|---|---|---|
| exact alias only | none | 15/20 | 0 | 1.0 |
| exact + BM25 | ratio 0.05 (no zero-wrong setting exists) | 20/20 | **1** | 0.8 |
| exact + bge-m3 | min_sim 0.78, margin 0.095 | 18/20 (20/20 with the size cue) | 0 | 1.0 |
| exact + bge-m3 + reranker | same | 18/20 (20/20 with the size cue) | 0 | 1.0 |

- On dev, the zero-wrong plateau is min_sim 0.68–0.78 and margin 0.045–0.095. The rule takes the
  conservative corner, so these are now the matcher defaults.
- **Change made on dev: the deterministic pack-size cue.** Both dev misses named the size
  ("the small 75 g one", "200 wala") while bge-m3 compared the two packs on "crunchy bites".
  When the models tie, a pack size in the message that appears in exactly one tied product name
  decides. Case counts are removed first, so "75 peti" is never read as 75 g. It reuses the
  clarification-answer resolver.

## 2. Ablation on the frozen test split, run once (`evals/matching_ablation.py`)

Evidence: `apps/daava/evals/results/matching_ablation_test_20261201_030409.json` (E).
Thresholds come from dev and nothing was tuned on test. Every variant has the size cue.

| variant (test, n=29) | wrong | correct / answerable | abstain recall | en | hi-Deva | hi-Latn | p50 / p95 ms |
|---|---|---|---|---|---|---|---|
| exact alias only | **0** | 20/23 | 1.0 | 7/9, 0 wrong | 6/7, 0 | 7/7, 0 | 0.1 / 0.2 |
| exact + BM25 | 5 | 21/23 | 0.17 | 7/9, 0 | 7/7, 2 | 7/7, 3 | 0.1 / 0.2 |
| exact + bge-m3 | 2 | 20/23 | 0.67 | 7/9, 0 | 6/7, 0 | 7/7, 2 | 196 / 413 |
| exact + bge-m3 + reranker | **0** | 20/23 | 1.0 | 7/9, 0 | 6/7, 0 | 7/7, 0 | 357 / 464 |

### What this shows (and does not)

- **The full SIE stack is as safe as exact aliases on test, but no better.** Both get 20/23 with
  0 wrong. Every correct test match came from an exact alias. The three paraphrases ("big Crunchy
  Bites pack" ×2, "बड़े वाले क्रंची") were missed by every variant. The SIE stack asked instead,
  which is safe but adds no coverage.
- **The reranker earns its place on safety.** bge-m3 alone matched "wafer" to the 60 g wafer
  twice, when the right move was to ask 60 g vs 120 g. The reranker vetoed both. On dev it changed
  nothing, so this rests on one message and its template variant.
- **BM25 is unsafe:** 5 wrong matches. It picks a product for "biscuits", "wafer" and
  "kurkuri ka maal".
- **Dev vs test:** on dev, SIE beat exact aliases (20 vs 15 correct, both 0 wrong). On test they
  tie. The test set has only 3 paraphrases. Its authors also wrote the aliases, so it leans towards
  alias wording, which flatters the exact baseline.
- The conservative min_sim (0.78) is the likely reason the paraphrases asked instead of matching.
  It can only be revisited on dev or on a new held-out set, not on this test split.

### Decision rule outcome

The rule written before the run said a model stays if it beats the variant without it:
- bge-m3 vs exact+BM25: 2 wrong vs 5 → kept.
- reranker vs bge-m3: 0 vs 2 wrong → kept.

Against the stricter deterministic baseline, exact aliases alone, the SIE stack **ties**. Under
CLAUDE.md ("must beat its deterministic baseline on a held-out set") that is not yet a win. **Open
for the user:** keep the SIE matcher and measure it on a larger, independently written held-out
paraphrase set, or fall back to exact aliases plus clarification questions.
