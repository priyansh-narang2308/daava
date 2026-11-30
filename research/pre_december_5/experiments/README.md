# experiments/

Fictional data only. Research harness, not product code.

| File | What | Cost |
|---|---|---|
| `baselines.py` | BM25/exact retrieval, rule extraction (dev + held-out), regex/checksum PII | $0 |
| `sie_validation.py` | SIE experiments PRE, R1, R2, X1–X10 with budget cap, `credits_debited` accounting, BLOCKED handling | paid (catalogue est. ≈ $0.03 for ALL) |
| `gen_pii_data.py`, `lib/indian_ids.py` | Synthetic Aadhaar (Verhoeff), GSTIN (mod-36), PAN, UPI, keys | $0 |
| `make_synthetic_media.py` | TTS clips (labelled synthetic) + printed invoice PNG | $0 |
| `kapso_mock/mock_webhook_test.py` | Local mock of Kapso webhooks | $0 |

```bash
python3 baselines.py
python3 sie_validation.py --dry-run ALL
uv run --python 3.12 --with sie-sdk==0.11.1 sie_validation.py --budget-usd 5 PRE
```
Put `SIE_API_KEY=...` in `.env` here. It is never logged, and it is excluded from the research zip.
