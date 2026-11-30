# Idea Portfolio — 32 ideas (16 per track)

Each idea answers 21 fields: **1** ID · **2** Name · **3** Problem · **4** User · **5** Evidence (grade, see market/) · **6** Why an agent (not a workflow) · **7** Agent loop · **8** SIE capabilities · **9** Frontier-LLM role · **10** Deterministic code · **11** Demo data (mock) · **12** Wow moment · **13** Differentiation · **14** Cookbook overlap · **15** External competitors · **16** 7-day feasibility · **17** Key risks · **18** Impact · **19** Business model · **20** Fit to organizer guidance · **21** Verdict.

Scores live in `04_WEIGHTED_RANKING.md`. Dated 2026-11-17; all ideas pre-Dec 5 and must be re-checked against official problem statements.

---

## Track 1 — Business Agents for India

### T1-01 Hisaab — B2B commitment ledger agent ★
3 Suppliers/distributors lose money and relationships because prices, credit days, partial deliveries, disputes and promises-to-pay live scattered across WhatsApp text, Hinglish voice notes, challan photos and a ledger that doesn't match. · 4 Owner/accountant of a small distributor or manufacturer (10–200 buyers). · 5 A/B delayed payments ₹7.34–8.1 lakh cr; 43B(h); C on WhatsApp-driven follow-ups. · 6 Evidence contradicts itself (voice note says ₹45k "after GST", invoice says ₹48k, buyer later says 5 cartons short); steps differ per party; owner asks open questions ("Sharma ji ka kitna sahi mein baaki hai?"). · 7 Ingest → classify each message → extract typed facts → link to invoice/order → reconcile vs ledger (new/same/different) → for conflicts, agent investigates (pulls evidence, asks owner) → compute true receivable incl. disputed amounts → plan follow-ups ordered by risk & relationship → draft Hinglish message → guard → human approves → track promise and re-plan when broken. · 8 Whisper ASR, LightOnOCR-3/GLM-OCR, GLiNER2.5-Decide, gliner2 schema, bge-m3 linking, bge-reranker-v2-m3 evidence, pii-redact, Qwen3Guard, optional Hy-MT2, Qwen3.8 for drafts. · 9 Claude: conflict resolution plan, open questions, follow-up strategy. · 10 Ledger arithmetic, ageing, 43B(h)/MSMED 45-day clocks, interest (3× bank rate per MSMED §16 — verify), promise tracking. · 11 3 synthetic buyer relationships: WhatsApp export `.txt` + 15 voice notes (team-recorded Hinglish) + 10 challan/invoice photos + CSV ledger. · 12 Drop a chat export; in ~60 s the screen shows "Ledger says ₹1,20,000. Evidence says ₹96,500 undisputed + ₹23,500 disputed (5 cartons short, voice note 12 Mar, 0:14)". Click → plays the clip. Agent drafts a polite Hinglish message that acknowledges the shortage and asks for the undisputed part. · 13 Reads what was *agreed*, not just what was invoiced; evidence-anchored; relationship-aware tone. · 14 turn_messages_into_actions (mechanics), check_call_against_claim, add_outside_notes (reconcile) — problem not covered. · 15 Khatabook, Vyapar, Credgenics (lender-side). · 16 Medium-high: all models on Serverless; risk is Hindi quality. · 17 Hinglish ASR/NER accuracy; synthetic-data credibility; scope creep. · 18 High (working capital for MSMEs). · 19 SaaS per business (₹999–2,999/mo) or via Tally/Vyapar integrations; later TReDS/lender data. · 20 Exactly matches preview keywords (relationship deals, credit terms, WhatsApp follow-ups, multilingual docs, manual workflows). · 21 **Primary candidate.**

### T1-02 ITC Chaser — GST input-credit mismatch agent
3 GSTR-2B vs purchase register mismatches block ITC; chasing suppliers is manual. · 4 Accountant/CA. · 5 B/C (Tally, ginesys). · 6 Each mismatch has a different cause (wrong GSTIN, not filed, amount typo) → different action. · 7 Match → classify cause → read invoice photo → draft supplier message → track. · 8 OCR, gliner2, Decide, embeddings for fuzzy supplier names. · 9 Plans per supplier. · 10 Matching, tax math. · 11 Synthetic 2B JSON + register CSV + invoice images. · 12 "₹38,400 ITC at risk; 3 suppliers; drafts ready." · 13 Chasing + reading docs; reconcilers stop at the report. · 14 Low. · 15 ClearTax, Tally, many CA tools. · 16 High. · 17 Mostly deterministic → agent depth questioned. · 18 Med-high. · 19 CA-firm SaaS. · 20 Partial (documents, follow-ups). · 21 Strong module to fold into T1-01.

### T1-03 Freight POD dispute resolver
3 Shortage/damage disputes between shipper, transporter, consignee. · 4 Logistics coordinator. · 5 C. · 6 Multi-party evidence, open-ended. · 7 Gather LR, POD photo, chats → detect damage/count → compute deduction per contract → draft claim. · 8 OCR, GroundingDINO/SAM3 counting, Decide, gliner2. · 9 Negotiation plan. · 10 Contract math. · 11 Synthetic photos. · 12 Photo shows 46 cartons vs 50 billed. · 13 Multi-party. · 14 check_delivery_against_po (H). · 15 Fretron, FreightFox. · 16 Medium (vision quality). · 17 Overlap; synthetic photos look fake. · 18 Med. · 19 TMS add-on. · 20 Good. · 21 Alternative.

### T1-04 Bolke Order — Hinglish voice-order capture with udhaar
3 Kirana/retailer orders arrive as voice notes with slang SKU names. · 4 Distributor order desk. · 5 B/C. · 6 Ambiguous SKUs need clarifying questions. · 7 ASR → extract items → match catalog → ask clarifications → create order → credit check. · 8 Whisper, gliner2, bge-m3, rerank. · 9 Clarification dialogue. · 10 Pricing, credit limit. · 11 Recorded voice notes + catalog. · 12 "do peti Parle-G bada wala" → SKU. · 13 Slang map. · 14 M (match_products, turn_messages). · 15 Many WhatsApp-commerce startups. · 16 High. · 17 Crowded. · 18 Med. · 19 SaaS. · 20 Good. · 21 Alternative / module.

### T1-05 43B(h) Buyer Compliance Copilot
3 Buyers must pay MSME suppliers in 15/45 days or lose deduction; don't know which suppliers are MSME or when the clock started. · 4 CFO/accountant of mid-size buyer. · 5 A/B. · 6 Udyam certificates, agreements, GRN dates scattered. · 7 Read Udyam certs & agreements → classify supplier → compute deadlines → prioritise payments. · 8 OCR, gliner2, Decide. · 9 Ambiguity resolution. · 10 Date math. · 11 Synthetic certs. · 12 "₹6.2 lakh deduction at risk this month." · 13 Buyer-side. · 14 M (check_kyc). · 15 Tally reports, CA tools. · 16 High. · 17 Mostly workflow. · 18 Med. · 19 SaaS. · 20 Medium. · 21 Module of T1-01 (supplier view).

### T1-06 ODR Case Builder
3 MSMEs filing delayed-payment complaints must assemble evidence. · 4 MSME owner/CA. · 5 A/B. · 6 Evidence selection is judgement. · 7 Gather invoices, POs, chats → timeline → interest calc → draft complaint. · 8 OCR, rerank, gliner2. · 9 Drafting. · 10 Interest. · 11 Synthetic. · 12 One-click evidence pack. · 13 — · 14 L. · 15 Legal-tech. · 16 High. · 17 Legal accuracy, niche usage (few cases resolved). · 18 Med. · 19 Per case. · 20 Medium. · 21 Feature of T1-01 (escalation path).

### T1-07 Dalal Deal Memory (textile/agri brokers)
3 Brokers negotiate rates between many buyers/sellers by voice/WhatsApp; memory is in their head. · 4 Broker. · 5 C (no hard data). · 6 Multi-party negotiation tracking. · 7 Extract offers/counter-offers → state per deal → suggest matches. · 8 ASR, gliner2, relations, embeddings. · 9 Matching strategy. · 10 Commission math. · 11 Synthetic. · 12 "Who offered 30s cotton under ₹260?" · 13 Novel niche. · 14 L. · 15 None found. · 16 Med. · 17 Weak evidence, hard to demo credibly. · 18 Med. · 19 Broker SaaS. · 20 Good. · 21 Reserve.

### T1-08 Site Diary — construction daily reports from voice
3 Contractors report labour/material by voice; billing disputes later. · 4 Site engineer/contractor. · 5 C. · 6 Varied. · 7 Voice → structured DPR → material reconciliation. · 8 ASR, gliner2, OCR of bills. · 9 Anomaly reasoning. · 10 Quantities. · 11 Synthetic. · 12 Material mismatch flag. · 13 — · 14 M (fill_work_order). · 15 Powerplay. · 16 Med. · 17 Domain knowledge. · 18 Med. · 19 SaaS. · 20 Medium. · 21 Reject.

### T1-09 CA Document Chaser
3 CA firms chase hundreds of clients for docs at deadlines. · 4 CA staff. · 5 C. · 6 Classify arbitrary uploads; personalised follow-ups. · 7 Checklist per client → classify uploads → missing list → reminders. · 8 OCR, Decide, gliner2. · 9 Plans. · 10 Checklists. · 11 Synthetic. · 12 "Client 14 sent Form 16 instead of 26AS." · 13 — · 14 H (index_and_check_received_documents, check_kyc). · 15 Practice-management tools. · 16 High. · 17 Overlap. · 18 Med. · 19 SaaS. · 20 Medium. · 21 Reject.

### T1-10 Arhtiya Mandi Ledger
3 Commission agents keep farmer/trader accounts by memory & paper. · 4 Arhtiya. · 5 C. · 6 Similar to T1-01. · 7 Voice + parchi photos → ledger. · 8 ASR, OCR. · 9 — · 10 Commission/market fee. · 11 Synthetic. · 12 Parchi photo → entry. · 13 Rural. · 14 M. · 15 Agri fintechs. · 16 Med. · 17 Handwritten Hindi OCR risk. · 18 High socially. · 19 Unclear. · 20 Good. · 21 Variant of T1-01 (vertical).

### T1-11 Export LC Discrepancy Checker
3 Banks reject export docs for LC discrepancies. · 4 Exporter doc team. · 5 C. · 6 — · 7 Docs vs LC terms. · 8 OCR, rerank. · 9 — · 10 Rules. · 11 Synthetic. · 12 Discrepancy list. · 13 — · 14 H (legal checks). · 15 Trade-finance software. · 16 Med. · 17 Workflow not agent. · 18 Med. · 19 — · 20 Low. · 21 Reject.

### T1-12 Dealer Service-Claim Triage
3 Appliance dealers get warranty claims via WhatsApp photos/voice. · 4 Dealer. · 5 C. · 6 — · 7 Classify, check warranty, route. · 8 OCR, Decide, vision. · 9 — · 10 Warranty dates. · 11 Synthetic. · 12 — · 13 — · 14 M (route_customer_emails, check_returned_item). · 15 CRM tools. · 16 High. · 17 Generic. · 18 Low-Med. · 19 — · 20 Medium. · 21 Reject.

### T1-13 Rate Memory — quote consistency for distributors
3 Salespeople quote different prices to the same buyer; disputes later. · 4 Distributor owner. · 5 C. · 6 — · 7 Extract quotes from chats → price history per buyer → flag inconsistencies. · 8 ASR, gliner2, embeddings. · 9 — · 10 Price math. · 11 Synthetic. · 12 "You quoted ₹42 to Gupta and ₹39 to his brother." · 13 — · 14 L. · 15 — · 16 High. · 17 Narrow. · 18 Med. · 19 — · 20 Good. · 21 Feature of T1-01.

### T1-14 MSME Loan Pack Builder
3 Lenders need bank statements, GST returns, ITRs organised. · 4 DSA/lender. · 5 B. · 6 — · 7 Classify docs, extract, compute ratios. · 8 OCR, gliner2. · 9 — · 10 Ratios. · 11 Synthetic. · 12 — · 13 — · 14 H (check_kyc, map_financial_statements). · 15 Perfios, FinBox. · 16 Med. · 17 Overlap, regulated. · 18 Med. · 19 — · 20 Low. · 21 Reject.

### T1-15 Pharma Distributor Reorder Agent
3 Chemists reorder by WhatsApp lists/photos of strips; substitutes, expiry, schemes. · 4 Pharma distributor. · 5 C. · 6 Substitutions need judgement. · 7 Read list → match SKUs (brand/generic) → stock check → propose. · 8 OCR, embeddings, rerank. · 9 Substitution reasoning. · 10 Stock, schemes. · 11 Synthetic. · 12 Strip photo → order. · 13 — · 14 M. · 15 Pharmarack, Retailio. · 16 Med. · 17 Regulatory sensitivity. · 18 Med. · 19 — · 20 Good. · 21 Reserve.

### T1-16 Broker Lead Follow-up (real estate)
3 Brokers lose leads in WhatsApp. · 4 Broker. · 5 C. · 6 — · 7 Extract requirements, match listings, follow up. · 8 ASR, embeddings. · 9 Planning. · 10 — · 11 Synthetic. · 12 — · 13 — · 14 L. · 15 Many CRMs. · 16 High. · 17 Generic CRM. · 18 Low. · 19 — · 20 Medium. · 21 Reject.

---

## Track 2 — Agentic Engineering

### T2-01 CI Failure Detective ★
3 Red CI wastes engineer hours: is it flaky, infra, dependency drift, or a real regression — and which commit? · 4 Dev on a team with a busy CI. · 5 B (ICST 2024 ≥2.5% time on flaky tests; Google/Atlassian figures via secondary sources). · 6 Steps differ per failure; result is code-checkable (rerun/bisect). · 7 Ingest failing job log → redact secrets → extract test, error type, files → Decide: flaky/infra/dependency/regression/test-bug (abstain if unsure) → retrieve similar past failures (embeddings) → rerank commits in range vs failure → hypothesis → action: rerun (flaky), open infra ticket, or propose fix via cascade (Qwen3.8 → Claude) → **verify by re-running the test** → PR comment with evidence. · 8 Decide, gliner2/NuNER, Qwen3-Embedding, Qwen3-Reranker, pii-redact, Qwen3Guard (injection in repo text), Qwen3.8 generate. · 9 Claude orchestrates investigation, writes fix when small model fails. · 10 Log parsing, git bisect, test rerun, stats on flake history. · 11 A demo repo with seeded failures (flaky timing test, broken dependency pin, real bug, infra timeout) + 200 historical runs. · 12 Push a commit; within a minute the PR shows "Real regression (0.91) — commit a1b2c3 changed `round()` in pricing.py; fix verified: 47/47 tests pass" vs "Flaky (0.84): seen 9× in 30 days; auto-rerun passed". · 13 Cheap SIE triage before expensive LLM; verified outcome. · 14 Low (flag_unusual_logs, route_coding_tasks patterns). · 15 Trunk, BuildPulse, Datadog, Copilot. · 16 High. · 17 Seeded demo may look toy; crowded space. · 18 Med-High. · 19 GitHub App per seat. · 20 Strong (SIE for classification, retrieval, reranking, extraction, guardrails — all five named). · 21 **Primary Track 2.**

### T2-02 Blast Radius — PR change-risk agent
3 Reviewers can't see which past incidents/owners a change touches. · 4 Reviewer. · 5 C. · 6 Investigation varies. · 7 Diff → retrieve related incidents, owners, tests → risk score → reviewers. · 8 Embeddings, rerank, gliner2, Decide. · 9 Reasoning. · 10 Ownership, coverage. · 11 Synthetic repo + incident history. · 12 "This touches the code behind INC-42." · 13 — · 14 L. · 15 LinearB etc. · 16 Med. · 17 Hard to show verifiable value. · 18 Med. · 19 — · 20 Good. · 21 Reserve.

### T2-03 Upgrade Pilot — dependency upgrade agent
3 Major-version upgrades break code. · 4 Dev. · 5 A (JPMorgan paper). · 6 Yes. · 7 Retrieve changelog/migration guide → extract breaking changes → find call sites → patch → test. · 8 Embeddings, rerank, gliner2 extraction of API changes, Qwen3.8 patches. · 9 Plan. · 10 Tests. · 11 Real OSS lib upgrade. · 12 Upgrade passes tests. · 13 — · 14 L. · 15 Renovate, Moderne, Copilot, lablab clones. · 16 Med. · 17 Crowded; big scope. · 18 Med. · 19 — · 20 Good (migrations named). · 21 Alternative.

### T2-04 Deprecation Sweeper (API migration)
Variant of T2-03 for internal APIs. Verdict: merge with T2-03.

### T2-05 Flake Quarantine & Root-cause
Subset of T2-01. Verdict: module of T2-01.

### T2-06 Postmortem-to-Test
3 Incidents recur because postmortems don't become tests. · 7 Read postmortem → extract failure condition → generate regression test → verify it fails on old code, passes on fix. · 8 gliner2, rerank, Qwen3.8. · 13 Novel verifiable loop. · 14 M (draft_postmortem). · 16 Med (needs realistic incidents). · 21 Reserve.

### T2-07 Tool-Call Firewall for coding agents
3 Coding agents run dangerous commands / leak secrets. · 7 Every proposed tool call → Decide (destructive? exfiltration?) + secret scan → allow/ask/deny. · 8 Decide, Qwen3Guard, pii-redact. · 14 M (fix_laptop guarded agent, screen_assistant_prompts). · 15 Built-in permission systems in Claude Code/Codex. · 21 Reject as product; borrow as component.

### T2-08 OSS Issue Triager
3 Maintainers drown in duplicate/low-quality issues. · 7 Classify, dedupe via embeddings, extract repro, attempt repro in sandbox. · 8 Decide, embeddings, gliner2. · 15 GitHub's own triage, Dosu. · 16 High. · 17 Crowded. · 21 Reserve.

### T2-09 Team-Convention Reviewer
3 Code review comments repeat. · 7 Retrieve past review comments relevant to diff → apply. · 8 Embeddings, rerank. · 15 CodeRabbit, Copilot review. · 21 Reject (crowded).

### T2-10 Log-to-Ticket SRE agent · overlap H with cookbook · **Reject**.
### T2-11 Runbook Executor · overlap H · **Reject**.

### T2-12 Prod-Error Test-Gap Finder
3 Production exceptions lack tests. · 7 Cluster errors → map to code → generate test. · 8 Embeddings, gliner2. · 16 Med. · 21 Reserve.

### T2-13 Prompt-Injection Firewall for agents reading repos
Component, not product. Overlap with screen_assistant_prompts. **Reject as product.**

### T2-14 Code Search with ColBERT over monorepo
3 Code Q&A. · 15 Sourcegraph Cody, Cursor. · 21 Reject (wrapper-ish).

### T2-15 Terraform Plan Risk Reviewer
3 Infra changes cause outages. · 7 Plan JSON → classify risky changes → retrieve policies/incidents → comment. · 8 Decide, rerank. · 15 Spacelift, env0 policy. · 16 Med. · 21 Reserve.

### T2-16 Agent Trajectory Auditor
3 Teams running coding agents can't tell why runs fail. · 7 Classify each step of agent traces (loop, wrong tool, hallucinated API) with Decide; cluster failures. · 8 Decide, embeddings. · 13 Meta & novel. · 16 Med. · 17 Needs trace data; abstract demo. · 21 Reserve.
