# Cookbook — All-Recipe Analysis

Accessed 2026-11-17. Results quoted from each README's "What came out" (live runs Nov 3–9 2026). Full extracted digest: `research/_sources/cookbook_digest.md`.

The brief asked 15 questions per recipe. To keep this usable we answer them as columns; questions that have the same answer for nearly every recipe are answered once here:
- **Data**: all synthetic (`make_data.py`) except finance/answer_questions_on_new_filing (SEC EDGAR) and healthcare/draft_internal_paper (PubMed).
- **Human in loop**: every recipe ends in a person approving/correcting (a "review" or "question" bucket).
- **Deterministic code**: Python owns arithmetic, dates, matching, thresholds; models only perceive/judge.
- **Reliability tactics**: thresholds+margins in `rules.yaml`, substring verification of extracted values, abstention buckets, selfcheck with recorded replies.
- **Frontier LLM**: only in `agentic/*` and the `agent.py` add-ons (Claude Opus/Sonnet 5.5 via Anthropic API).
- **India relevance**: none of the 50 recipes are India-specific, Hindi/Indic, WhatsApp, credit-terms or GST.

Legend W/A = workflow / agent. Overlap = risk that a hackathon idea looks like this recipe (H/M/L) for our shortlisted ideas.

## agentic/
| Recipe | Problem | W/A | SIE models | Result | Reusable pattern | Overlap risk |
|---|---|---|---|---|---|---|
| diagnose_high_bill_complaints | Explain a utility bill jump with a source per line | Agent (Claude) + RAG | Qwen3-Embedding-4B, Qwen3-Reranker-4B, LightOnOCR-3, pii-redact | 7/10 (8, 8 earlier runs) | Agentic RAG over a manual, cite every line, Python recomputes bill | M for any "explain a dispute" idea |
| fix_laptop_compliance_with_guarded_agent | Agent changes MDM state; small models guard each step | Agent | GLiNER2.5-Decide (injection/intent guard), Reranker-4B, LightOnOCR-3, pii-redact | 9/9 | **Small-model guard before every side-effecting tool call** | L (pattern to borrow) |
| flag_unusual_logs_and_investigate | Log templates in Python, embed only new, agent investigates anomalies | Workflow → agent | Qwen3-Embedding-4B, Reranker-4B, pii-redact | 5/5 | Cheap pre-filter then agent only on odd cases | H for "log anomaly agent" Track 2 ideas |
| route_coding_tasks_to_open_models_first | Send coding tasks to ruff → Qwen3.8 → Claude, tests verify | Agent router | GLiNER2.5-Decide, Qwen3.8-27B-FP8 | 14/15; $0.22 vs $0.57/run | **Cascade with verifiable done-check** | H for "cheap coding agent router" ideas |
| screen_applicants_through_mcp_server | MCP server masks PII; Claude screens blind | Agent via MCP | Reranker-4B, LightOnOCR-3, pii-redact | 6/7 | Privacy via MCP tool boundary | L |

## ecommerce/
| Recipe | Problem | W/A | Models | Result | Pattern | Overlap |
|---|---|---|---|---|---|---|
| categorize_products_into_taxonomy | Product → taxonomy node + required attributes | W | Emb-4B, Rerank-4B, gliner2 | review by specialist | Retrieve candidate nodes → rerank → extract attrs | L |
| match_products_to_catalog | Same product / variant / new | W | Emb-4B, SigLIP, Qwen3.8 judge | 10/14 | Multimodal dedupe + LLM judge | M for "SKU normalization" (Track 1 distributor) |
| rerank_search_within_filters | Rerank without breaking filters | W | Rerank-4B | 8/10 | Hard filters in code, rerank inside | L |
| search_products_by_photo_and_text | Photo/text/both search | W | SigLIP | 13/13 | Multimodal embed | L |
| tag_products_from_photo_and_text | Tag listings against tag lists | W | Qwen3.8 (vision) | 11/14 | — | L |

## finance/
| Recipe | Problem | W/A | Models | Result | Pattern | Overlap |
|---|---|---|---|---|---|---|
| alert_on_counterparty_news | Route news about counterparties to owners | W + agent.py | NuNER_Zero, GLiNER2.5-Decide | 10/10 | Entity → registry match → decision | L |
| answer_questions_on_new_filing | Standing questions on a new 10-K, vs last year | W | Rerank-4B, Qwen3.8 | 8/8 | Diff answers across versions | L |
| check_kyc_documents_against_policy | KYC docs vs policy, list missing | W + agent.py | LightOnOCR-3, gliner2 | 12/12 | OCR → schema → policy rules in YAML | M for any "document checklist" Track 1 idea (e.g. GST/loan docs) |
| map_financial_statements_to_template | Map statements to template, check totals | W | Rerank-4B | 7/7 | Python totals check | M for "credit underwriting from statements" |
| summarize_case_with_sources | Rolling case summary, cited, no card data | W | Qwen3.8, NuNER, pii-redact | 6/7 | Incremental summary with citations | M for "relationship history summary" |

## healthcare/
| Recipe | Problem | W/A | Models | Result | Pattern | Overlap |
|---|---|---|---|---|---|---|
| add_outside_notes_to_chart | Mark outside notes new/matching/different | W | Rerank-4B, gliner2 | 10/10 | **Reconcile new facts vs existing record (new/same/different)** | M — closest analogue to our "reconcile chat vs ledger" step |
| draft_internal_paper_from_outline | Draft paper citing own reports + PubMed | W/agentic | Emb-4B, Rerank-4B, Qwen3.8 | 8/9 | Cited generation | L |
| process_faxed_referrals | Fax → intake draft | W | LightOnOCR-3, gliner2 | 8/8 | OCR → schema | L |
| pseudonymize_clinical_notes | Pseudonymize with log | W | pii-redact, NuNER, gliner_multi_pii | 12/13 | Redaction log | L |
| search_clinical_guidance | Put answering passage first | W | Rerank-4B | 9/9 | Rerank | L |

## insurance/
| Recipe | Problem | W/A | Models | Result | Pattern | Overlap |
|---|---|---|---|---|---|---|
| check_call_against_claim_record | Recorded call vs saved claim fields | W | parakeet, gliner2 | 7/7 | **Audio → fields → diff vs record; keep both values when caller corrects** | M — voice-note-vs-ledger is similar mechanics (but English, insurance) |
| check_invoice_against_claim | Invoice vs claim before payment | W + agent.py (SIU) | LightOnOCR-3, gliner2 | pass | OCR invoice → line-item checks | M for "invoice vs PO/challan" Track 1 ideas |
| create_coverage_brief_for_claim | Coverage brief with exact quotes | W | Rerank-4B, Qwen3.8 | 8/10 | Quote verification | L |
| match_claimed_items_to_receipts | Items ↔ receipts, list missing proof | W | LightOnOCR-3, gliner2 | 8/8 | Many-to-many matching | M |
| summarize_claim_for_handover | Handover summary cited | W | Qwen3.8, pii-redact | 8/9 | — | L |

## legal/
| Recipe | Problem | W/A | Models | Result | Pattern | Overlap |
|---|---|---|---|---|---|---|
| check_citations_against_sources | Do cited sources say that? | W | Rerank-4B, Qwen3.8 | 9/9 | Python catches changed words | L |
| check_contracts_for_required_clauses | Regulatory clause presence | W | Rerank, Qwen3.8, OCR | 5/5 | Clause checklist | M for "MSME agreement checker" |
| index_and_check_received_documents | Index a received batch, find gaps | W | Decide, gliner2, OCR | — | Page-count/stamp checks | L |
| redact_documents_with_log | Redact to agreed rules | W | pii-redact | 8/8 | — | L |
| review_contract_against_playbook | NDA vs playbook | W + agent.py | gliner2 | 3/6 | Playbook in YAML | M |

## manufacturing/
| Recipe | Problem | W/A | Models | Result | Pattern | Overlap |
|---|---|---|---|---|---|---|
| answer_from_equipment_manual | Maintenance Q&A with page | W | colqwen3, Qwen3.8 | 10/10 | Visual-doc retrieval | L |
| check_delivery_against_po | Delivery note + certs vs PO | W | LightOnOCR-3, gliner2 | 12/12 | **Delivery doc ↔ PO line check** | **H** for "challan vs PO" Track 1 ideas — must not be our core |
| check_parts_in_assembly_photos | Missing bolts in photos | W | SAM3 | 10/10 | Segmentation counting | L |
| fill_work_order_from_notes | Tech notes → work-order form | W | Decide, gliner2 | 7/10 | Notes → form | M |

## personal/
| Recipe | Problem | W/A | Models | Result | Pattern | Overlap |
|---|---|---|---|---|---|---|
| keep_facts_current_from_notes | Fact sheet from notes, voice memos, scans | W | Emb-4B, Rerank-4B, Qwen3.8, OCR, parakeet | 10/10 | **Facts updated from multimodal notes, with source** | M |
| turn_messages_into_actions | Messages (text/voice/photo) → calendar holds, payments, replies, to-dos | W (agent tool optional) | parakeet, LightOnOCR-3, GLiNER2.5-Decide, gliner2 | 12/12 | **Message type decision → typed fields → Python rules** | **H** mechanically for any "WhatsApp messages → actions" idea. Differentiators we need: B2B multi-party *state over time*, Hindi/Hinglish, credit/dispute reconciliation, agentic follow-up |

## retail/, security/, sre/
| Recipe | Problem | W/A | Models | Result | Overlap |
|---|---|---|---|---|---|
| retail/check_returned_item_against_sale | Return vs sale | W | GLM-OCR, Qwen3.8 | 5/7 | L |
| retail/check_shelf_from_photo | Stock/price from shelf photo | W | GroundingDINO, GLM-OCR, Qwen3.8 | 3/4 problems | M for kirana shelf ideas |
| retail/route_customer_emails | Route emails, escalate safety | W | Decide, gliner2 | 8/12 | M for "support router" |
| security/find_detection_gaps | Attacker tools not covered | W | gliner-relex | 6/6 | L |
| security/screen_assistant_prompts | Prompt screening | W | Qwen3Guard, OCR | 13/14 | L (borrow) |
| security/triage_reported_phishing | Phishing triage + IOCs | W | Decide, gliner2 | 7/7 | L |
| security/triage_threat_reports | Reports vs asset inventory | W | NuNER | 10/11 | L |
| sre/draft_postmortem_from_incident_data | Postmortem with sources | W | Qwen3.8 | 8/9 | **H** for "postmortem agent" |
| sre/match_alerts_to_runbooks | Alerts → runbooks | W | Emb-4B, Rerank-4B, Qwen3.8 | 7/8 | **H** for "runbook RAG SRE agent" |
| sre/redact_logs_before_sharing | Redact secrets in logs | W | pii-redact, NuNER | 12/13 | M |
| sre/route_alerts_to_owners | Alert → owning team | W | Decide | 11/11 | **H** for "alert router" |

## fine_tuning/, why_sie/
| Recipe | Point | Result |
|---|---|---|
| fine_tune_a_decision_model | GLiClass fine-tuned on 100 rows, served via SIE | 140/150 messages; 52/60 pages; ~5 s training on laptop | 
| find_when_a_gpu_pays_off | Break-even of renting GPU vs per call | 2/3 mixes, 0 errors in 55,080 req |
| kill_a_worker_under_load | Queue survives worker kills | 0 lost of 115,337 req |
| measure_cold_starts_and_bursts | Cold start reality | median 85 s (57–242) |
| pack_five_models_on_one_gpu | Agent's 5 models on fewer GPUs | cost table |
| serve_more_models_than_fit | LRU loading cost | 22% of requests waited a load, median 10.5 s |
| share_one_gpu_between_two_sglang_models | SGLang co-location | 1/3 setups |

**Notable**: fine_tuning recipe shows a 100-row custom decision model is cheap — a strong originality lever (e.g. fine-tune a Hinglish "message type" classifier on 100 labelled rows) if Hinglish zero-shot underperforms.
