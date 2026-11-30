# Market Differentiation Summary

| Candidate | Closest competitors | What they do | Our claimed difference | Strength of claim | Evidence still needed |
|---|---|---|---|---|---|
| H0 Hisaab (original) | Tagaada/OrderDak Collections, Khatabook, Vyapar | Reminders, reply parsing, promises, MSMED | Hinglish + voice + evidence | **Weak**: core overlaps | — (dropped) |
| H1 Sauda | Tagaada (English replies only), OrderDak (no voice/handwriting) | — | Reconstruct agreed terms from voice/handwriting/Hinglish with evidence | Medium, if Hinglish works | X1/X3 results; interviews |
| N1 Milaan | Tagaada CA view (collects confirmations), AI Accountant (vendor bill matching, reconciliation marketing: https://www.aiaccountant.com/products/vendor-bill-matching), Tally | Collect confirmations; match bank/bills | **Explains** two-party ledger differences with evidence, converges both closing balances, round-trips with counterparty | Medium-strong | Check whether AI Accountant or Tally already reconciles counterparty statements (not verified today); 3 CA interviews |
| N2 Scheme-claim recovery | Brand-side TPM/claims software; distributor DMS | Brand-run claim workflows | Distributor-side: reads scheme circulars (images, Hindi), computes eligible claims, builds claim packs, tracks deductions | Strong originality, unvalidated pain size | Disputes are documented (Honasa vs AICPDF: https://cwv.yourstory.com/2024/11/honasa-clarifies-quantum-unsold-inventory-distributors-body); need distributor interviews and sample circulars |
| CI Failure Detective | GitHub, CircleCI, Nx, BuildPulse, Trunk | Log → fix → PR | Cheap triage tier | **Weak** | — |
| E2 Flake Fixer | Trunk, BuildPulse | Detect, quarantine, claim fix | Reproduce + statistical proof | Medium-weak | Check vendor docs |
| E6 PII Leak Plumber | Semgrep/CodeQL, GitGuardian, log DLP | Static rules / downstream masking | Runtime detection + source fix + proof; Indian PII types (Aadhaar, PAN, UPI); DPDP context | Medium-strong | Verify DPDP Rules timeline from a primary source; vendor docs |
| E9 Model Migration | Eval tools | Measure | Decide + plan + shadow-verify on your data | Medium | Superlinked judges' interest (likely) |
| E10 Drift Sentinel | Doc testers | Run snippets | Judge model-output drift vs prose | Medium (niche) | Run on cookbook: is there drift at all? |

## Takeaways
1. In Track 1, **settling** (explaining and agreeing a balance) is less contested than **chasing** (reminders).
2. In Track 2, any "CI log → fix PR" idea now competes with GitHub itself. Ideas where SIE's own models are the core (PII detection, retrieval evaluation) differentiate better and fit the sponsor better.
3. Name competitors in the pitch. Judges likely know Tagaada-style tools and GitHub auto-fix.
