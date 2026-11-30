# Top-10 Comparison (plus the two original front-runners)

> **Weights are ours (from the iteration-2 brief), not official.** Problem 15 · Originality 15 · Agentic 15 · SIE 15 · Feasibility 15 · Impact 10 · UX 5 · Reliability 5 · Ecosystem 5. Scores 1–10, single rater (research author), 2026-11-17. Script: `score_iteration2.py` in this folder.

Shortlisting: of the 20 new ideas, 8 were dropped before scoring because of a decisive weakness:
- N5: no data, and photos don't prove quantities.
- N6: health-data sensitivity, and it overlaps cookbook recipes.
- N7: a checklist checker that overlaps cookbook mechanics.
- N8: OCR on blister packs.
- N9: overlaps OrderDak.
- N10: unverified pain, and the same pattern as N1 with a weaker problem.
- E3 and E7: low SIE fit.
- E4, E5, E8: crowded or overlap the cookbook (E5).

Scored: 7 new ideas + H0, H1, CI Failure Detective and T2-06 for reference (12 rows).

| # | Candidate | Track | P | O | A | S | F | I | U | R | E | **Total** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | N1 Milaan: two-party ledger reconciliation | 1 | 8 | 8 | 8 | 8 | 7 | 9 | 8 | 8 | 6 | **78.5** |
| 2 | E6 PII Leak Plumber | 2 | 7 | 8 | 8 | 9 | 7 | 8 | 7 | 8 | 7 | **77.5** |
| 3 | E10 Recipe/README Drift Sentinel | 2 | 6 | 8 | 8 | 8 | 8 | 7 | 6 | 8 | 9 | **75.5** |
| 3 | E9 Retrieval Model Migration | 2 | 6 | 8 | 7 | 10 | 7 | 7 | 6 | 8 | 9 | **75.5** |
| 5 | E2 Flake Fixer with proof | 2 | 8 | 6 | 9 | 7 | 6 | 9 | 7 | 8 | 6 | **73.5** |
| 6 | H1 Sauda (Hisaab reframed) | 1 | 8 | 7 | 8 | 9 | 5 | 8 | 8 | 6 | 5 | **73.0** |
| 6 | N2 Scheme-claim recovery | 1 | 7 | 9 | 7 | 8 | 6 | 8 | 7 | 7 | 5 | **73.0** |
| 6 | E1 Bisect Hunter | 2 | 7 | 7 | 9 | 6 | 7 | 8 | 7 | 9 | 6 | **73.0** |
| 9 | T2-01 CI Failure Detective (iteration 1) | 2 | 7 | 5 | 7 | 8 | 8 | 6 | 7 | 8 | 6 | **69.0** |
| 10 | N3 GST notice responder | 1 | 8 | 6 | 7 | 7 | 6 | 7 | 6 | 6 | 4 | **66.0** |
| 11 | H0 Hisaab original (iteration 1) | 1 | 8 | 4 | 7 | 8 | 6 | 7 | 7 | 6 | 4 | **65.0** |
| 11 | T2-06 Postmortem-to-Test (iteration 1) | 2 | 6 | 8 | 8 | 6 | 5 | 6 | 6 | 8 | 5 | **65.0** |

## Why the originals fell
- **H0 Hisaab 83.5 → 65.0:** originality 9→4 (Tagaada/OrderDak, competitors/01). Agentic 9→7: once reminders and promises are table stakes, what's left is the reconciliation, which N1/H1 take over.
- **CI Failure Detective 80.5 → 69.0:** originality 7→5 and impact 7→6 (GitHub, CircleCI, Nx, BuildPulse, Trunk; competitors/02).

## Sensitivity
| Weighting | Top 6 |
|---|---|
| Base | N1 78.5 · E6 77.5 · E10 75.5 · E9 75.5 · E2 73.5 · H1/N2/E1 73.0 |
| Equal | N1 77.8 · E6 76.7 · E10 75.6 · E9 75.6 · E1 73.3 · E2 73.3 |
| Feasibility 30 | N1 77.4 · E6 76.5 · E10 76.1 · E9 74.8 · E1 72.6 · E2 71.7 |
| Originality 30 | N1 78.7 · E6 77.8 · E10 76.1 · E9 76.1 · N2 75.2 · H1 72.6 |
| SIE 30 | E6 79.1 · N1 78.7 · E9 78.7 · E10 76.1 · H1 75.2 · N2 73.9 |
| Problem + Impact 25/20 | N1 79.6 · E6 77.1 · E2 75.4 · H1 74.2 · E10 73.8 · E9 73.8 |
| Agentic 30 | N1 78.7 · E6 77.8 · E10 76.1 · E2 75.7 · E1 75.2 · E9 74.8 |

## Reading the numbers
- **The top 8 span 5.5 points (78.5 → 73.0).** Under our own rule (<5 points = tie), N1, E6, E10, E9 and E2 are **effectively tied**. The ranking guides attention; it does not choose for us.
- N1 and E6 sit in the top 2 under every weighting, which makes them the most robust pair, one per track.
- E10 and E9 depend on Ecosystem and SIE weights. They fall when Problem + Impact dominate, which is likely if official criteria stress real-world impact.
- **Stress tests:**
  - N1 if the problem is not validated by interviews (P 8→6, I 9→7): 73.5. That is still in the tie band but no longer leading.
  - E6 if PII detection recall is poor (S 9→7, R 8→6): 73.5.
  - H1 if Hinglish fails (F 5→3, R 6→4): 69.0, which drops it out of the tie band.
