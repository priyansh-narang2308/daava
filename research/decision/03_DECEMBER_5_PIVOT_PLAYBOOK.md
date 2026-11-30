# December 5 Pivot Playbook

Goal: decide within **3 hours** of the problem statements being released.

## Step 1 — Read & log (30 min)
Copy each official statement verbatim into `research/02_RULES_AND_UNCERTAINTIES.md` (new "Official" section). Record: allowed tracks, whether teams must pick a listed statement, mandatory SIE usage, allowed external models/APIs (Claude? non-SIE ASR?), evaluation criteria and weights, submission format (repo, video, deck, deployed URL), demo format/length, data rules (mock allowed?), team/IP rules.

## Step 2 — Map statements to our engine (30 min)
| If a statement mentions… | Then |
|---|---|
| payments, receivables, credit, collections, follow-ups, distributors, MSME, WhatsApp | **Hisaab as planned** |
| orders, catalog, kirana, retail ordering | Hisaab engine + order vertical (T1-04) |
| GST, invoices, compliance, accounting | Hisaab + ITC Chaser module (T1-02) foregrounded |
| logistics, freight, delivery, POD | Engine + freight vertical (T1-03) |
| brokers, agri, mandi, textiles | Engine + vertical (T1-07 / T1-10) |
| customer support, multilingual service | Engine retargeted: conversation → commitments made *to* customers |
| CI, testing, flaky, build | **CI Failure Detective** |
| migrations, upgrades | Upgrade Pilot (T2-03) with CI Detective's verify loop |
| SRE, incidents | Avoid runbook clone; Postmortem-to-Test (T2-06) or CI Detective framing |
| code review, change risk | Blast Radius (T2-02) |

## Step 3 — Re-score (30 min)
Replace our weights in ideation/04 with the official criteria and weights. Re-run the score script. If the #1 changes by more than 5 points, follow the new #1.

## Step 4 — Feasibility gates (90 min, parallel)
- Get an SIE key; check the free credit amount and that the target models are on Serverless.
- **Language test**: 20 Hinglish voice clips (team-recorded) through Whisper; 150 chat lines through Decide + gliner2; 5 challan photos through LightOnOCR-3 and GLM-OCR. Thresholds in decision/01.
- If Claude/Anthropic use is not allowed: switch planner to SIE Qwen3.8-27B / GLM-5.3-Flash tool calling (supported via /v1/chat/completions; validate args ourselves).

## Step 5 — Commit
Write a one-paragraph decision with the reasons, then start Day 1. No re-opening the choice after Day 1 unless a gate fails.
