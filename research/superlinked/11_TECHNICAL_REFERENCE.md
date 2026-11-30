# Technical Quick Reference (copy-ready, verified against docs/cookbook 2026-11-17)

> Research artefact, not application code. Snippets are from docs/cookbook patterns, to be validated hands-on Day 1.

```python
import os
from sie_sdk import SIEClient
from sie_sdk.types import Item
c = SIEClient(api_key=os.environ["SIE_API_KEY"])          # Serverless

# encode (hybrid)
r = c.encode("BAAI/bge-m3", [Item(id="m1", text="kal tak 40 peti bhej dena")],
             output_types=["dense", "sparse"], is_query=True)

# score / rerank
s = c.score("Qwen/Qwen3-Reranker-4B", query=Item(text=q), items=[Item(id=i, text=t) for i, t in cands])

# typed decision (cookbook schema)
schema = {"msg_type": {"type": "choice", "instructions": "What is this business message doing?",
          "criteria": {"order": "asks for goods", "promise_to_pay": "commits to pay by a time",
                       "dispute": "disputes quantity, quality, price or an invoice",
                       "payment_confirmation": "says money was sent", "other": "anything else"}}}
d = c.extract("fastino/GLiNER2.5-Decide", [Item(text=line)], output_schema=schema)
probs = d[0]["data"]["msg_type"]["probabilities"]

# schema fields
fields = {"type": "object", "properties": {
  "amount": {"type": "string", "description": "money amount mentioned"},
  "due_date": {"type": "string", "description": "when payment or delivery is promised"},
  "invoice_ref": {"type": "string", "description": "invoice or bill number"}}}
f = c.extract("fastino/gliner2-large-v1", [Item(text=line)], output_schema=fields)

# speech
t = c.extract("openai/whisper-large-v3-turbo", [Item(audio={"data": ogg_bytes, "format": "ogg"})])
text = t[0]["data"]["text"]

# OCR
o = c.extract("lightonai/LightOnOCR-3-4B", [Item(images=[png_bytes])])

# PII
p = c.extract("superlinked/pii-redact", [Item(text=line)])   # entities with offsets → mask
```

HTTP equivalents: `POST https://api.superlinked.com/v1/{encode|score|extract|generate}/{model}` with `Authorization: Bearer sk-sie-…`, `Accept: application/json`.

Thresholds to start from (cookbook): decision min score 0.50, min margin 0.15; windows 120–180 words with overlap; treat gliner2 HTTP 500 on Serverless as "nothing found".
