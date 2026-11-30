# Deployment & Operations (for a 7-day build)

Sources (2026-11-17): `/serverless`, `/docs/cloud/*` (sie-relay, billing), `/docs/deploy/*` (local, docker, k8s), `/docs/engine/*`, cookbook `why_sie/measure_cold_starts_and_bursts`, CHOOSING_WHERE_MODELS_RUN.md, SELF_HOSTING.md.

| Option | Setup | Models available | Cold start | Cost | Verdict |
|---|---|---|---|---|---|
| **SIE Serverless** | API key from console.superlinked.com ("no credit card required") | 46 catalog models incl. Whisper, LightOnOCR-3, GLM-OCR, gliner2, Decide, pii-redact, Qwen3 emb/rerank, Qwen3.8 | median 85 s (57–242) reranker; 133–182 s large gen; Relay covers gen+extract only | per call (see 07); free credit amount **unknown** | **Primary** |
| SIE Local (Mac, `sie-server[local]`) | pip install | default bundle: embeddings, rerankers, GLiNER; MLX gen | model load seconds–minutes | free | Fallback for encode/score and offline dev |
| Docker CPU/CUDA image | `ghcr.io/superlinked/sie-server:latest-cpu-default` | default bundle only; OCR/ASR need other bundles | — | own GPU | Only if Serverless credits run out and a GPU is available |
| Cluster (Helm/Terraform) | K8s | all | — | — | Not for hackathon |

## Operating rules for demo day
1. **Pre-warm** every model 10–15 min before judging with a tiny request; keep a background ping every few minutes.
2. `wait_for_capacity=True`, `provision_timeout_s` explicit; show a "warming model…" state instead of failing.
3. **Record/replay**: cache every SIE response by (model, input hash) to disk; demo can run from cache if network fails (cookbook selfcheck does the same with recorded replies). Be transparent that a cached mode exists.
4. Budget: log credits per call; set a spend limit in console.
5. Secrets in `.env`, never in repo.
6. Monitor `fallback_reason`/`served_by` to show where Relay served cold requests.
