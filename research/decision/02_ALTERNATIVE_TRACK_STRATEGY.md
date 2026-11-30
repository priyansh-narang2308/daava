# Alternative Track Strategy — CI Failure Detective (Track 2)

Use if: the Hinglish test fails, the Track 1 statements don't fit, or the team is engineering-heavy with no Hindi speaker to build the gold data.

## Architecture
```mermaid
flowchart LR
  CI[Failed job log + diff + history] --> RED[pii-redact + regex secrets]
  RED --> NER[gliner2 / NuNER: test, file, error, version]
  NER --> DEC[GLiNER2.5-Decide: flaky / infra / dependency / regression / test-bug, abstain]
  DEC --> EMB[Qwen3-Embedding: similar past failures]
  DEC --> RR[Qwen3-Reranker: commits in range vs failure]
  EMB & RR --> AG[Claude agent: hypothesis, plan]
  AG --> ACT{Action}
  ACT -- flaky --> RERUN[rerun + quarantine suggestion]
  ACT -- infra --> TICKET[ticket draft]
  ACT -- regression --> FIX[Qwen3.8 fix → tests → escalate to Claude]
  FIX --> VERIFY[re-run tests]
  RERUN & TICKET & VERIFY --> G[Qwen3Guard on outgoing text] --> PR[PR comment with evidence]
```
## Scope
Must: 4 failure classes, culprit ranking, cascade fix, verified re-run, PR comment, metrics. Should: flake history stats, Postmortem-to-Test module (T2-06). Won't: multi-language repos, real GitHub App publish.

## 7-day plan
D0 statements + repo choice · D1 seeded repo + 200-run history generator + gold labels · D2 triage pipeline + eval · D3 retrieval/rerank of history and commits · D4 agent + cascade fix + verify · D5 GitHub Action + PR comment · D6 metrics, README, dry runs · D7 buffer/submit.

## Differentiation pitch
"Most red builds don't need a frontier model. We triage every failure with SIE for fractions of a cent, call Claude only for real regressions, and prove each diagnosis with a re-run."
