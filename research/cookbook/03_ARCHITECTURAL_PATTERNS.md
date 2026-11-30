# Cookbook — Architectural Patterns

Extracted from all 50 recipes (2026-11-17). These are the patterns Superlinked's own engineers chose; matching their idiom signals "uses SIE meaningfully".

| # | Pattern | Where | Shape | Use in our build |
|---|---|---|---|---|
| P1 | **Perceive → type → rule** | ~35 recipes | OCR/ASR/NER (SIE) → schema fields (gliner2) → Python rules from YAML → status bucket | Core of every evidence-ingestion step |
| P2 | **Decide-then-extract** | turn_messages_into_actions, route_customer_emails, fill_work_order | GLiNER2.5-Decide picks message type → type-specific schema | Message-type router for WhatsApp lines |
| P3 | **Abstain with margins** | all Decide recipes | top ≥ 0.50 and top−second ≥ 0.15 else "question" | Never act on ambiguous messages |
| P4 | **Verify extraction is in source** | gliner2 recipes | drop values not substrings of the window | Anti-hallucination for amounts/dates |
| P5 | **Retrieve → rerank → cite → verify quote** | diagnose_high_bill, coverage_brief, citations, postmortem | Emb + Rerank-4B + LLM + Python quote check | Evidence panel for every claim the agent makes |
| P6 | **Cheap filter, agent on residue** | flag_unusual_logs, agent.py add-ons | Python/SIE handle common cases; frontier LLM only on odd ones | Cost story; agent only on conflicts |
| P7 | **Cascade with done-check** | route_coding_tasks | small model first, escalate on failed tests | Track 2 core; Track 1 reply drafting via Qwen3.8 with Claude fallback |
| P8 | **Guard each side effect** | fix_laptop_compliance, screen_assistant_prompts | Decide/Qwen3Guard check before tool execution; injection phrase rules | Before "send WhatsApp reminder" / "open PR" |
| P9 | **PII boundary before frontier** | all 5 agentic | pii-redact → placeholders → LLM → re-hydrate | Chats contain phones, UPI IDs, names |
| P10 | **Reconcile new vs existing record** | add_outside_notes, check_call_against_claim | new / matching / different, keep both values on conflict | Commitment-ledger reconciliation |
| P11 | **Rules in YAML, models swappable** | all | `rules.yaml` holds model IDs + thresholds | Show "swap model" table in README |
| P12 | **Honest measurement** | all | selfcheck + live run counts incl. misses + cost per run via credits metadata | Our eval harness and README |
| P13 | **Mock systems of record** | all | `crm.py`, `pim.py`, `claims_system.py` | Mock Tally/ledger, mock WhatsApp, mock CI |
| P14 | **MCP as privacy boundary** | screen_applicants | MCP server masks before the agent sees | Optional: expose our ledger as MCP server for Claude Desktop |

## Workflow vs agent rule (cookbook README, paraphrased)
Use an agent only when: a person is at the screen asking open questions; or the steps are unknown but the result is code-checkable; or a workflow meets input it wasn't built for. Otherwise a workflow. **Implication**: our agent must have a genuinely open-ended part (resolving contradictory evidence, choosing which follow-up, answering the owner's questions) and a code-checkable outcome (ledger balances, tests pass).
