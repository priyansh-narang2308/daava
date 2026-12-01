# 12: Source Register (Phase 3)

| # | Source | Accessed | Used for | Type |
|---|---|---|---|---|
| S1 | https://luma.com/f7ef30j2 (event page) | 2026-11-17 | Tracks, Dec 5 release, mock data allowed, SIE in Track 2 | Official |
| S2 | https://superlinked.com/models (Serverless catalogue) | 2026-11-10, re-checked 2026-11-19 (unchanged) | Model availability, prices, catalogue scores | Vendor |
| S3 | superlinked.com/docs (saved dump `research/_sources/llms-full.txt`, 82 pages) | 2026-11-17 | SDK call shapes, Relay, errors, `credits_debited` field | Vendor docs |
| S4 | PyPI `sie-sdk` 0.11.1, installed locally; source of `sie_sdk/types.py`, `client/sync.py` read | 2026-11-19 | `estimate()` (free quote), `RequestMetadata.credits_debited`, result types, no balance API | Package source (executed import) |
| S5 | PyPI search for `superlinked-sdk` | 2026-11-19 | Package does not exist; the correct name is `sie-sdk` | Registry |
| S6 | github.com/superlinked/cookbook (digest `research/_sources/cookbook_digest.md`) | 2026-11-17 | Decide / gliner2 / Whisper / OCR call shapes; recipe rules | Vendor code |
| S7 | docs.kapso.ai `/docs/platform/webhooks/{overview,security,advanced,message-events}` | 2026-11-17 | Signature, idempotency, batching, retries, payloads incl. audio transcript | Vendor docs |
| S8 | docs.kapso.ai sandbox, pricing FAQ, rate limits, coexistence pages | 2026-11-17 | Sandbox limits, free plan, history sync | Vendor docs |
| S9 | UIDAI Verhoeff check digit for Aadhaar; GSTIN structure (state code + PAN + entity + Z + mod-36 check) | general public knowledge; implemented and self-tested in `lib/indian_ids.py` | Synthetic ID generation and checksum validation | Public spec (not re-fetched) |
| S10 | `research/iteration_2/*` | — | Prior candidates, requirement register, X0–X10 plan | Internal |
| S11 | PyPI `sie-server` 0.11.1 (`[local]` extra), installed in `.sie-local/`; `sie_sdk/cache.py` read (HF download + ignore patterns), server log | 2026-11-19 | Self-hosting, local model list, disk-pressure eviction behaviour, `SIE_DISK_CACHE_ENABLED` | Package source + executed |
| S12 | PyPI `anthropic` 2.10.0; `inspect.signature(beta.messages.create)` | 2026-11-19 | Confirms `fallbacks`, `output_config`, `betas` params used by `starter_kit/kit/llm.py` | Package (executed import) |
| S13 | Claude API skill reference (bundled with Claude Code) | 2026-11-19 | Model IDs and prices, adaptive thinking on Opus 5.5, manual tool loop, stop reasons | Vendor docs |
| S14 | https://vipratech.in/use-cases/distributor-claim-recovery/ | 2026-12-01 | "Claim Recovery for Distributors": tracks claims raised per principal, reconciles credit notes and principal ledgers, reads Tally exports/claim sheets/credit notes, prepares principal-format claim sheets/proofs | Competitor product page |
| S15 | https://vipratech.in/use-cases/distributor-scheme-claims/ | 2026-12-01 | "Distributor Scheme Claims Settlement": brand-side trade marketing rule register for checking distributor claim sheets and display photos | Competitor product page |
| S16 | https://bizom.com/trade-promotion-management/ | 2026-12-01 | Brand-side TPM ("retail trade promotions"): scheme design, smart assignment, budget control, and field execution | Competitor product page |
| S17 | https://beatroute.io/platform/distributor-management-system/ | 2026-12-01 | "Distributor management software for Consumer Brands": connects brands and distributors for orders, billing, stock, schemes, and claims | Competitor product page |
| S18 | https://www.fieldassist.com/agentic-ai-in-dms | 2026-12-01 | "FAi DMS Agent": AI DMS positioned for consumer brands and enterprises | Competitor product page |

## Executed artefacts (this phase)
| Artefact | Produces |
|---|---|
| `experiments/baselines.py` | `results/baseline_{retrieval,extraction,pii,summary}.json`, `baseline_retrieval.csv` |
| `experiments/gen_pii_data.py` | `data/pii_lines.jsonl` (seed 2026) |
| `experiments/make_synthetic_media.py` | `data/speech_synthetic/*.wav` (TTS), `data/images/invoice_01.png` |
| `experiments/kapso_mock/mock_webhook_test.py` | `results/kapso_mock_results.json` |
| `experiments/sie_validation.py` | `results/run_summary_*.json`, `exp_*.json`, `calls_*.jsonl` (calls only after a key is supplied) |

## Not used
- No real personal data, no real business records, no real voice recordings.
- No secondary blog claims about SIE or Kapso quality.
