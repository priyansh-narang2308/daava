# Originality / Overlap Matrix

Rule from organizers: "Originality matters… don't simply reproduce an existing project." Scoring: 0 = no overlap, 3 = essentially a cookbook recipe. Accessed 2026-11-17.

| Candidate idea (see ideation/01) | Closest recipe(s) | Mechanical overlap | Problem overlap | Net risk | What makes it different |
|---|---|---|---|---|---|
| T1-01 Hisaab — B2B commitment ledger from WhatsApp/voice/challans | turn_messages_into_actions; check_call_against_claim_record; add_outside_notes_to_chart | 2 | 0 | **Low–Med** | Multi-party commercial *state over time* (promises, credit terms, disputes, price agreements), Hindi/Hinglish, reconciliation vs ledger, agentic relationship-aware follow-up, 43B(h)/MSMED context |
| T1 "Challan vs PO checker" | check_delivery_against_po | 3 | 2 | **High** | Avoid as core |
| T1 KYC/loan-doc checker for MSME | check_kyc_documents_against_policy | 3 | 1 | High | — |
| T1 GST ITC mismatch chaser | none (closest map_financial_statements) | 1 | 0 | Low | GSTR-2B vs purchase register, vendor follow-ups |
| T1 Kirana voice-order to catalog | match_products_to_catalog, turn_messages_into_actions | 2 | 1 | Med | Hinglish SKU slang, credit (udhaar) |
| T1 Freight POD/shortage dispute agent | check_delivery_against_po, check_invoice_against_claim | 2 | 1 | Med | Multi-party (shipper, transporter, consignee), photos+LR |
| T2 CI Failure Detective | flag_unusual_logs; route_coding_tasks | 1 | 0 | **Low** | Flaky vs infra vs regression decision, commit rerank, re-run verification |
| T2 Alert → runbook SRE agent | match_alerts_to_runbooks, route_alerts_to_owners, draft_postmortem | 3 | 3 | **High** | Avoid |
| T2 Cheap coding router | route_coding_tasks_to_open_models_first | 3 | 3 | High | Avoid |
| T2 Dependency-upgrade/migration agent | none | 0 | 0 | Low (but crowded externally: Dependabot, Renovate, Moderne, GitHub Copilot) | Changelog retrieval + breaking-change extraction |
| T2 PR blast-radius / change-risk agent | none | 0 | 0 | Low | Code-ownership + incident-history retrieval |
| T2 Test-gap finder | none | 0 | 0 | Low | — |
| T2 Log anomaly investigator | flag_unusual_logs_and_investigate | 3 | 3 | High | Avoid |

Conclusion: the cookbook covers English-language document/claims/SRE workflows densely and **nothing India-specific, multilingual-B2B, or CI-failure-specific**. Our two front-runners sit in those gaps; we should openly credit borrowed patterns (P2–P10) in our README, which is the honest and native approach.
