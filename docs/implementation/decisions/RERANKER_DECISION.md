# Decision Record: `Qwen/Qwen3-Reranker-0.6B` in SKU Matching

**Status:** Retired from default pipeline (`Daava(..., use_rerank: bool = False)`), `2026-12-01`
**Rule Applied (`CLAUDE.md` / `evals/matching_ablation.py`):** A model stays in the production pipeline only if it improves on the variant without it: fewer wrong matches, or equal wrong matches and more correct matches.

## Measured Evidence Across Held-Out Splits
| Split | `exact+bge-m3` | `exact+bge-m3+rerank` | Latency (`p50` / `p95` ms) | Keep Rule (`beats`) | Result JSON |
|---|---|---|---|---|---|
| `dev` (`n=25`) | `16/16`, `0` wrong | `16/16`, `0` wrong | `0` delta | Tie | [calibration_dev_20261201_181624.json](../../../apps/daava/evals/results/calibration_dev_20261201_181624.json) |
| `holdout3` (`n=39`) | `5/23`, `0` wrong | `5/23`, `0` wrong | — | `False` | [matching_ablation_holdout3_20261201_113119.json](../../../apps/daava/evals/results/matching_ablation_holdout3_20261201_113119.json) |
| `holdout4` (`n=37`) | `15/20`, `0` wrong | `15/20`, `0` wrong | `303.4 / 2664.6` vs `531.7 / 9142.3` | `False` | [matching_ablation_holdout4_20261201_182213.json](../../../apps/daava/evals/results/matching_ablation_holdout4_20261201_182213.json) |

## Decision & Implementation Impact
1. Set `Daava(..., use_rerank: bool = False)` as the default so live claim handling uses `BAAI/bge-m3` + `urchade/gliner_multi_pii-v1` + deterministic family/size cues without paying `+228 ms` p50 / `+6.48 s` p95 latency or extra MPS model worker memory.
2. Retain `SIE.score()` (`Qwen/Qwen3-Reranker-0.6B`), `EntityIndex(..., use_rerank=True)`, and `evals/matching_ablation.py` intact so the ablation and smoke tests remain reproducible.
