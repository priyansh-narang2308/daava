# Score (Reranking) — Research

Sources (2026-11-17): `/docs/score`, `/docs/score/models`, `/docs/score/multivector`, `/docs/reference/sdk`, `/models#rerank`, `/serverless` comparison table, cookbook MODELS.md swap table.

## API [DOC]
```python
r = client.score("Qwen/Qwen3-Reranker-4B", query=Item(id="q", text=q),
                 items=[Item(id=f"c{i}", text=t) for i, t in enumerate(cands)],
                 instruction="Given a supplier message, find the invoice it disputes")  # instruction-tuned rerankers
# r["scores"] = [{"item_id","score","rank"}...] sorted, rank 0 = best
```
HTTP: `POST /v1/score/{model}` `{"query":{"text":…},"items":[…]}`; also `/v1/rerank` (common wire shape). ColBERT: score client-side with `maxsim()` on precomputed multivectors.

## Model options
| Model | Serverless | Quality (AskUbuntu nDCG@10, catalog) | Notes |
|---|---|---|---|
| `Qwen/Qwen3-Reranker-4B` | Yes, $0.0425/1M tok, 55 ms/query | 0.697; 0.912 "right doc first" on 499 Qs (vs Voyage rerank-3 0.926, Cohere Rerank 4 Pro 0.842, Claude Haiku 5.5 0.838) | Cookbook default in 16 recipes; takes `instruction` |
| `Qwen/Qwen3-Reranker-0.6B` | Yes, $0.017/1M | 0.670 | Scores crowd near 1.0; worse when many close candidates (cookbook) |
| `BAAI/bge-reranker-v2-m3` | (bge-m3 rerank priced) | 0.676 | Multilingual, 8192 ctx — best bet for Hinglish |
| `mixedbread-ai/mxbai-rerank-large-v2` | self-host | 0.691 | Best in 10-K benchmark |
| `jinaai/jina-reranker-v2-base-multilingual` | self-host | 0.655 | Multilingual, 1024 ctx |
| `Qwen/Qwen3-VL-Reranker-2B` | Yes | 0.666 | Image+text pairs |
| `lightonai/GTE-ModernColBERT-v1` | Yes | — | Late interaction |
| `tencent/R3-rerank-0.6b` | Yes | — | Scores squeezed 0.2–0.8 (cookbook) |

## Score interpretation [DOC + cookbook]
- Cross-encoder scores are logits or model-specific scales; "relative order is what matters" (quickstart). Qwen3-Reranker returns ~0–1. **Thresholds are model-specific**: every swap in cookbook MODELS.md broke fixed thresholds. Use *margins* (top1 − top2) plus an absolute floor, both in config.
- Cost: one forward pass per pair — keep candidates 50–200.

## Where reranking materially raises agent reliability
1. **Evidence selection before an LLM writes anything** (cookbook `check_citations_against_sources`, `create_coverage_brief_for_claim`): rerank passages, pass only top-k with IDs, then Python verifies quotes exist. Cuts hallucinated citations.
2. **Entity linking under ambiguity**: which of 14 open invoices does "woh pichla wala maal" refer to? Rerank invoice summaries against message + context; abstain when margin < τ.
3. **Tool/route selection** (catalog "request routing"): rerank tool descriptions or runbooks against an alert.
4. **Commit/diff blame** (Track 2): rerank commits in a CI range against a failure signature.
5. **Self-check**: score(LLM claim, cited source) as a cheap entailment-ish check (indicative only; not a calibrated NLI).

## Metrics to report
Recall@k of first stage, nDCG@10/MRR after rerank, abstention rate, latency p50 (from `timing`), cost via credits metadata. See 10_EVALUATION_BENCHMARKS.
