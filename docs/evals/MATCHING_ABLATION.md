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

## 3. Holdout-2: written blind to the alias list (DECISION-06)

Evidence: `apps/daava/evals/results/matching_ablation_holdout2_20261201_030857.json` (E).
The data was committed in `c9c9b19` before scoring and was scored once. Thresholds are unchanged
from dev.

- **Writer:** local Ollama `gemma4:e2b`, seeded (`scripts/make_holdout2.py`). It saw only product
  display names and plain pack descriptions ("the larger of its two packs"), never the alias list.
  It is model-written text, not real retailer language.
- **Labels:** written by hand from what each message says. Deviations from the scenario are noted
  in `data/holdout2/labels.json`.
- **Size:** 39 messages, 23 answerable and 16 must-ask. 16 English, 10 Hinglish, 13 Devanagari.

| variant (holdout-2, n=39) | wrong | correct / answerable | abstain recall | en | hi-Deva | hi-Latn | p50 ms |
|---|---|---|---|---|---|---|---|
| exact alias only | 6 | 2/23 | 0.81 | 1/9, 2 wrong | 0/8, 2 | 1/6, 2 | 0.2 |
| exact + BM25 | **13** | 10/23 | 0.63 | 4/9, 4 | 4/8, 5 | 2/6, 4 | 0.1 |
| exact + bge-m3 | 6 | **7/23** | 0.81 | 3/9, 2 | 3/8, 2 | 1/6, 2 | 259 |
| exact + bge-m3 + reranker | 6 | **7/23** | 0.81 | 3/9, 2 | 3/8, 2 | 1/6, 2 | 503 |

### What this shows

- **bge-m3 beats the deterministic exact-alias baseline on blind text.** It gets 7 vs 2 correct
  with the same wrong count. That meets the CLAUDE.md bar ("beat its deterministic baseline on a
  held-out set") for bge-m3, on this small fictional set.
- **The reranker adds nothing here.** On the first test split it removed 2 wrong matches. Across
  both held-out sets it changed 2 decisions, so it stays on for safety, at about 250 ms per
  message.
- **BM25 is the least safe:** 13 wrong. Not used.
- **All 6 wrong matches are catalogue errors, not model errors.** "masala munch", "namkeen" and
  "मसाला मंच नमकीन" are aliases of the 150 g pack, but they name the whole family. Every variant
  trusts an exact alias, so "the larger Masala Munch pack" and "Masala Munch, no size" were sent to
  150 g. (Masala Munch is not in the scheme, so in the full pipeline this ends as NO_ENTITLEMENT,
  not a wrong payout. The flaw would pay the wrong product for an eligible family.) "choco wafer"
  has the same flaw for the 60 g wafer, but this writer said "Choco Creme Wafer", so it did not
  trigger.
- **Most paraphrases are asked about, not matched.** "larger pack", "family size" and "बड़े पैक"
  usually produce a question. That is safe but costs coverage. The conservative min_sim (0.78)
  chosen on dev is the likely cause.

### Not done here, on purpose

Holdout-2 has now been seen. Fixing the family-name aliases, or retuning min_sim against these
results, would turn it into tuning data. Any later score on it must be labelled post-hoc. The
fix and its re-check need a fresh blind set.

## 4. Family-name fix, relabel, and a clean re-measure on holdout-3

### What changed (commits `17dc06b`, `6413f86`)

- **Catalogue.** "masala munch", "namkeen", "मसाला मंच नमकीन", "choco wafer", "chocolate wafer" and
  "चॉको वेफर" now sit on every pack of their family, not on one pack.
  - An exact hit on a family name narrows the choice to that family.
  - bge-m3 may then pick the pack from the size phrase, under the same thresholds. Texts shared by
    several packs are ignored by dense similarity because they cannot tell the packs apart.
  - Otherwise Daava asks, e.g. "150 g or 400 g?".
- **Labels.** 7 dev/test messages had been labelled from those aliases, e.g. "25 cases of choco
  wafer". Their text never names a pack, so the text-only label is now "ask". Sharma's "masala
  munch" claims still resolve to 150 g through the ledger, which is NO_ENTITLEMENT because the
  product is not in the scheme.
  - Every relabelled row is tagged `relabelled_2026-12-01_family_alias`.
  - The manifest now keeps every message on its original side of the split. The split is
    byte-for-byte the same IDs as before.
- **Dev re-calibration** (`calibration_dev_20261201_112801.json`): the same thresholds were chosen
  (min_sim 0.78, margin 0.095). bge-m3 16/16 with 0 wrong, exact aliases 11/16.

### Post-hoc re-scores (sets already seen: NOT held-out evidence)

| set (post-hoc) | exact | +BM25 | +bge-m3 | +bge-m3+reranker |
|---|---|---|---|---|
| test, 20 answerable after relabel | 17, 0 wrong | 17, 1 wrong | 17, 0 wrong | 17, 0 wrong |
| holdout-2, 23 answerable | 0, 0 wrong | 5, 1 wrong | 5, 0 wrong | 5, 0 wrong |

Holdout-2 wrong matches dropped from 6 to 0. Two earlier "correct" answers for small Masala Munch
were only right because the faulty alias happened to point at the small pack. Those messages now
get a question.

### Holdout-3: fresh blind set, scored once (`4feb1ec` frozen before scoring)

Evidence: `apps/daava/evals/results/matching_ablation_holdout3_20261201_113119.json` (E).

- Same local writer (`gemma4:e2b`) and scenarios as holdout-2, with new seeds (5000+), so the two
  sets are correlated in style.
- 39 messages: 23 answerable and 16 must-ask; 15 English, 11 Hinglish, 13 Devanagari.
- Labels are hand-written from the text.

| variant (holdout-3) | wrong | correct / answerable | abstain recall | en | hi-Deva | hi-Latn |
|---|---|---|---|---|---|---|
| exact alias only | 0 | 0/23 | 1.0 | 0/10 | 0/8 | 0/5 |
| exact + BM25 | **2** | 5/23 | 1.0 | 3/10, 1 wrong | 1/8 | 1/5, 1 wrong |
| exact + bge-m3 | **0** | **5/23** | 1.0 | 3/10 | 2/8 | 0/5 |
| exact + bge-m3 + reranker | **0** | **5/23** | 1.0 | 3/10 | 2/8 | 0/5 |

### Conclusions

- **Safe on blind text:** bge-m3 made 0 wrong matches and asked on all 16 must-ask messages.
- **Better than the deterministic baseline:** 5 correct vs 0 for exact aliases, which meets the
  CLAUDE.md bar on this set. BM25 reaches the same 5 but adds 2 wrong.
- **Reranker:** no effect on holdout-2 or holdout-3. It removed 2 wrong matches on the original
  test split, before the family fix. Whether it is still needed is an open question; it costs about
  250 ms per message.
- **Coverage is the weak point.** Only 22% of answerable blind messages are matched. Most
  "bigger / smaller / family pack" wording leads to a clarification question. Because the most
  conservative thresholds were chosen, the cost of an error here is a question, not a wrong payout.
  Raising coverage is the next piece of work. It must be tuned on dev and confirmed on a new
  blind set.

## 5. Size-word cue, dev re-calibration, and blind `holdout-4` (`2026-12-01`)

### Changes developed on `dev` (`e81902b`)

- **Latin diacritic folding (`normalise_alias`):** folds Latin accents (`Crème` -> `creme`) while keeping Devanagari characters unchanged under `NFC`.
- **Additional English/Hinglish/Devanagari filler words in `STOPWORDS` (`matching/index.py`)**: prevents filler words such as `"वाले"`, `"वाला"`, `"वाली"`, `"जी"`, `"cartons"`, `"trade"` from diluting 1–4 word spans.
- **Deterministic relative size cue (`resolve_size_word` in `matching/matcher.py`):** when candidates tie on a same-stem two-pack family (distinct pack weights, exact same non-numeric product stem), unambiguous size words (`bigger`/`bada`/`family pack`/`बड़ा` vs `smaller`/`chhota`/`छोटा`) resolve to the larger or smaller pack. Polite kin phrases (`bade bhaiya`) and conflicting cues abstain.
- **Isolated two-pack family band (`family_min_sim = 0.70`):** when `lead.dense` falls in `[0.70, min_sim)` and top-2 siblings beat the 3rd SKU by at least `margin`, `_judge_dense` yields `AMBIGUOUS` across those 2 siblings instead of discarding the family as `NO_MATCH`. Generic nouns (such as `"biscuits"` at `0.675` on `dev`) remain below `0.70` and still return `NO_MATCH`.
- **Dev calibration (`evals/results/calibration_dev_20261201_181624.json`):** `select()` chose `min_sim = 0.78`, `margin = 0.145` (even stricter safety margin than `0.095`), achieving `16/16` (`0` wrong, `abstain_recall = 1.0`, `option_recall = 0.7778`) for both `exact+bge-m3` and `exact+bge-m3+rerank`, and raised `bm25_ratio` to `0.4` (`16/16`, `1` wrong on `dev`).

### Blind `holdout-4`, frozen in `e81902b` and scored once

Evidence: `apps/daava/evals/results/matching_ablation_holdout4_20261201_182213.json` (E).

- Writer: `gemma4:e2b` (seed base `9000`), hand-labelled from text (`37` messages after dropping 2 verbatim duplicates of `holdout2`: `20` answerable, `17` must-abstain).
- `9` English, `8` Devanagari, `3` Hinglish answerable; remaining `17` must-abstain.

| variant (`holdout-4`, `n=37`) | wrong | correct / answerable | coverage | abstain recall | en | hi-Deva | hi-Latn | p50 / p95 ms |
|---|---|---|---|---|---|---|---|---|
| `exact` | `0` | `3/20` | `15%` | `1.0` | `2/9` | `1/8` | `0/3` | `0.1 / 0.2` |
| `exact+bm25` | `0` | `15/20` | `75%` | `1.0` | `8/9` | `5/8` | `2/3` | `0.2 / 0.7` |
| `exact+bge-m3` | **`0`** | **`15/20`** | **`75%`** | **`1.0`** | `8/9` | `4/8` | `3/3` | `303.4 / 2664.6` |
| `exact+bge-m3+rerank` | **`0`** | **`15/20`** | **`75%`** | **`1.0`** | `8/9` | `4/8` | `3/3` | `531.7 / 9142.3` |

### Conclusions & Reranker Decision (`docs/implementation/decisions/RERANKER_DECISION.md`)

- **Blind coverage jumped from `22%` (`holdout-3`) to `75%` (`15/20`) on `holdout-4` with `0` wrong matches and `1.0` abstain recall (`17/17`).** `exact+bge-m3` outperformed `exact` (`15/20` vs `3/20`) and beat `exact+bm25` on Hinglish (`3/3` vs `2/3`), while `BM25` failed safety on `test` (`5` wrong) and `holdout-3` (`2` wrong).
- **`Qwen/Qwen3-Reranker-0.6B` is retired from the default pipeline (`use_rerank=False`):** across two consecutive blind splits (`holdout-3` and `holdout-4`), it added `0` correct matches and prevented `0` wrong matches (`keep: False`), while increasing median latency by `+228 ms` and p95 tail latency by `+6.48 s`.
