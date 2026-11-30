# SDK, API & Integrations

Sources (2026-11-17): `/docs/reference/sdk`, `/docs/reference/api`, `/docs/reference/errors`, `/docs/integrations/*`, `/docs/migrate/*`, cookbook `sie_calls.py`.

## Clients
- Python: `pip install sie-sdk` → `from sie_sdk import SIEClient; from sie_sdk.types import Item`. `SIEClient(api_key=os.environ["SIE_API_KEY"])` targets Serverless; `SIEClient("http://localhost:8080")` targets local. Async client available. msgpack wire by default.
- TypeScript SDK exists (same primitives).
- OpenAI SDK with `base_url="https://api.superlinked.com/v1"` for chat/embeddings/rerank/transcriptions/decisions; Anthropic SDK for `/v1/messages`.

## Error handling (SDK exceptions) [DOC + cookbook]
`SIEError` base · `SIEConnectionError` · `RequestError` (4xx) · `InputTooLongError` · `ServerError` · `ProvisioningError` (503 PROVISIONING, Retry-After) · `PoolError` · `LoraLoadingError` · `ModelLoadingError` / `ModelLoadFailedError` · `EstimateUnroutableError` · `ResourceExhaustedError`. Cookbook also handles billing errors (`InsufficientCreditsError`, `SpendLimitError`, `AccountInactiveError`, `RateLimitError`) and marks 401/402/403/404 fatal (no retry).

**Our wrapper (to copy from cookbook `sie_calls.py`)**: one function per primitive that records model, latency (`timing.total_ms`), credits (`credits_debited_decimal`), served_by/fallback_reason, and raises fatal vs retryable. This becomes the "SIE telemetry" panel in the demo.

## Framework integrations listed in docs
LangChain, LlamaIndex, Haystack, DSPy, CrewAI, Chroma, Qdrant, Weaviate, LanceDB, pgvector, Elasticsearch/OpenSearch, Vespa etc. (integration pages, partially read — see 02_DOCUMENTATION_COVERAGE).

## Recommendation
- **Native Python SDK directly**, no orchestration framework. Reasons: fewer layers to debug in 7 days; judges see SIE calls explicitly; cookbook does the same.
- **Agent loop**: Anthropic Python SDK tool use (Claude) — same as all 5 cookbook agents. Tools are thin Python functions that call SIE + local state.
- **Storage**: SQLite for the ledger/state; numpy (or LanceDB) for vectors.
- **Optional**: expose tools as an MCP server (cookbook P14) so the same agent runs inside Claude Desktop for the demo.
- UI: Streamlit or a small FastAPI + HTMX page; WhatsApp is mocked (chat-export `.txt` + media files), consistent with organizer note "You can use mock APIs and sample datasets".
