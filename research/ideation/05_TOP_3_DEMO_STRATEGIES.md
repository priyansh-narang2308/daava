# Top 3 — Demo Strategies

Assumes a ~5–7 min live demo + Q&A on Dec 12 (format unconfirmed; re-check Dec 5).

## A. Hisaab (T1-01)
**Story**: "Gupta Distributors, Indore. 60 buyers. Every balance in the ledger is 'roughly right'."
1. **0:00** — The problem in one slide: ₹7.34 lakh cr delayed (cite), and a real-looking chat screenshot of a messy negotiation.
2. **0:45** — Upload the WhatsApp export for "Sharma Traders" (text + 6 voice notes + 3 challan photos) and the ledger CSV. A live progress strip shows each SIE stage with model name, ms and credits.
3. **1:45** — Result: Ledger ₹1,20,000 → Evidence ₹96,500 undisputed + ₹23,500 disputed. Click "disputed": the voice note plays ("paanch carton kam aaye the…"), the transcript is highlighted and the challan photo shows 45 vs 50.
4. **2:45** — The agent's investigation trace (Claude): it found a price change promised on 3 Mar ("₹420 se ₹405 kar denge") that the invoice ignored, and asks the owner a question: "Did you agree to ₹405?" The owner clicks Yes and the balance recomputes.
5. **3:30** — Follow-up plan across 3 buyers, ranked by risk, with Hinglish drafts. The guard blocks one draft that threatened legal action against a key account. The owner approves one.
6. **4:15** — Buyer replies "Friday tak 50 bhej denge". The agent logs the promise; time is fast-forwarded and Friday passes; the agent re-plans with a gentler nudge and offers the MSMED/ODR path as a last resort.
7. **5:00** — Honest-metrics slide: per-stage accuracy on the gold set, misses, cost per 1,000 messages SIE vs Claude-only.
**Backup**: cached replay mode if Serverless is cold; pre-recorded video.

## B. CI Failure Detective (T2-01)
1. Push 4 commits to the demo repo, each producing a different red build.
2. The PR comments appear: Flaky (auto-rerun green), Infra (runner OOM, ticket drafted), Dependency drift (`requests` 3.0 pin, changelog line cited), Real regression (culprit commit ranked #1; Qwen3.8 fix fails tests, escalates to Claude, fix passes 47/47).
3. Cost panel: SIE triage $0.0004 per failure vs Claude-only $0.12.
4. Misses slide.

## C. ITC Chaser (T1-02), if combined with Hisaab
Show "ITC at risk ₹38,400" as a second tab of Hisaab for the same supplier relationships. It turns the product into a two-sided money-in/money-out assistant. Only if Days 1–4 go well.

## Demo principles
- Every number on screen links to its source evidence.
- Show the abstentions and questions; they prove reliability.
- Show SIE model names and costs live; this is judged by Superlinked.
- Never fake a live step; label cached replay honestly.
