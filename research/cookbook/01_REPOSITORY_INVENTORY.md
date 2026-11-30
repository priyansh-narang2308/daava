# Cookbook — Repository Inventory

Repo: https://github.com/superlinked/cookbook (cloned read-only to `research/_sources/cookbook`, accessed 2026-11-17). Not modified.

| Fact | Value |
|---|---|
| HEAD | `763880414` — 2026-11-16 "docs(why_sie): mention SIE v0.11.1's placement planner (#40)" |
| First commit | 2026-10-31 "chore: first commit" |
| Commits | 201 in 17 days (very active, written just before the hackathon) |
| License | Apache-2.0 |
| Recipes | **50** in 13 folders |
| Top-level docs | README (index + "Workflow or agent?" philosophy), MODELS.md (model swap table with measured effects), CHOOSING_WHERE_MODELS_RUN.md, SELF_HOSTING.md, AGENTS.md (rules for AI contributors), CONTRIBUTING, SECURITY, `tools/` (shared lint/checks), ruff.toml |

## Folder census
| Folder | # | Recipes |
|---|---|---|
| agentic | 5 | diagnose_high_bill_complaints · fix_laptop_compliance_with_guarded_agent · flag_unusual_logs_and_investigate · route_coding_tasks_to_open_models_first · screen_applicants_through_mcp_server |
| ecommerce | 5 | categorize_products_into_taxonomy · match_products_to_catalog · rerank_search_within_filters · search_products_by_photo_and_text · tag_products_from_photo_and_text |
| finance | 5 | alert_on_counterparty_news · answer_questions_on_new_filing · check_kyc_documents_against_policy · map_financial_statements_to_template · summarize_case_with_sources |
| healthcare | 5 | add_outside_notes_to_chart · draft_internal_paper_from_outline · process_faxed_referrals · pseudonymize_clinical_notes · search_clinical_guidance |
| insurance | 5 | check_call_against_claim_record · check_invoice_against_claim · create_coverage_brief_for_claim · match_claimed_items_to_receipts · summarize_claim_for_handover |
| legal | 5 | check_citations_against_sources · check_contracts_for_required_clauses · index_and_check_received_documents · redact_documents_with_log · review_contract_against_playbook |
| manufacturing | 4 | answer_from_equipment_manual · check_delivery_against_po · check_parts_in_assembly_photos · fill_work_order_from_notes |
| personal | 2 | keep_facts_current_from_notes · turn_messages_into_actions |
| retail | 3 | check_returned_item_against_sale · check_shelf_from_photo · route_customer_emails |
| security | 4 | find_detection_gaps · screen_assistant_prompts · triage_reported_phishing · triage_threat_reports |
| sre | 4 | draft_postmortem_from_incident_data · match_alerts_to_runbooks · redact_logs_before_sharing · route_alerts_to_owners |
| fine_tuning | 1 | fine_tune_a_decision_model |
| why_sie | 6 | find_when_a_gpu_pays_off · kill_a_worker_under_load · measure_cold_starts_and_bursts · pack_five_models_on_one_gpu · serve_more_models_than_fit · share_one_gpu_between_two_sglang_models |

## Standard recipe anatomy
`README.md` (Background → Problem → Example → How it works (mermaid) → What came out → Where it fails → Try another model) · `recipe.py` (the workflow) · `rules.yaml` (every model ID and threshold — never in code) · `selfcheck.py` (offline tests with recorded replies) · `make_data.py` (synthetic data generator) · `data/` · mock system files (`pim.py`, `claims_system.py`, `ehr.py`, `slack.py`…) · `sie_calls.py` (call wrapper recording credits/latency, in agentic recipes) · `agent.py` (in 6 non-agentic recipes: an agent for "odd jobs" the workflow can't handle) · `pyproject.toml` + `uv.lock`.

## Model usage frequency (from rules.yaml)
Qwen3-Reranker-4B (≈17) · Qwen3.8-27B-FP8 (≈15) · gliner2-large-v1 (≈13) · LightOnOCR-3-4B (≈12) · GLiNER2.5-Decide (≈8) · pii-redact (≈8) · Qwen3-Embedding-4B (≈7) · NuNER_Zero (≈6) · parakeet-tdt (3) · SigLIP (2) · GLM-OCR (2) · Qwen3Guard (1+) · SAM3, GroundingDINO, colqwen3, gliner-relex, GLiClass (1 each). **Whisper, bge-m3 (outside why_sie), MADLAD/Hy-MT2, Florence-2, relations in business recipes: barely or never used** → room to differentiate.

## Git-history observations
- Burst authorship Oct 31–Nov 16 2026; all "live runs" dated Nov 3–9 2026 → recipes are fresh, likely what judges/mentors know by heart.
- Late commits concentrate on `why_sie` (infrastructure economics) and security hardening (masking secrets in outputs, failing on malformed guard replies) → Superlinked cares about *reliability and honest measurement*.
- Every README reports exact pass counts **including failures** ("3 of 6 NDAs came out as expected"). This is the house style; a submission that reports its own misses honestly will read as native.
