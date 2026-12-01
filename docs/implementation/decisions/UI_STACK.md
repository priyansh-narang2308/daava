# DECISION-04: UI Stack (`DAAVA-066`)

**Status:** Decided (`2026-12-01`)
**Choice:** Single-file HTML/CSS/JS console (`apps/daava/frontend/src/index.html`) served directly by FastAPI (`apps/daava/backend/api/app.py`).

## Context
`apps/daava/frontend/src/` was empty while the FastAPI backend already exposed `/claims`, `/claims/{id}`, `/claims/{id}/approve`, `/runs/distributor`, `/outbox`, and `/webhooks/kapso`. `starter_kit/app/static/index.html` proved a single-file console pattern without a separate Node toolchain.

## Alternatives Considered
1. **Next.js + Tailwind SPA:** Separate Node runtime/build pipeline, CORS or reverse-proxy config, extra dependency install and CI steps.
2. **Single-file HTML/CSS/JS served by FastAPI (`GET /`):** Zero external packages, runs immediately alongside `uvicorn`, uses native browser fetch against live JSON endpoints, no hardcoded demo data.

## Consequences
- No npm downloads or bundler steps (`$0`, zero supply-chain additions).
- Console strictly reflects live backend state from `/meta`, `/claims`, `/claims/{id}`, `/claims/{id}/trace`, `/activity`, `/outbox`, and `/demo/*` (when `DAAVA_ENV=development`).
- Launch locally from repo root with:
  ```bash
  PYTHONPATH=.:starter_kit SIE_BASE_URL=http://127.0.0.1:8090 uv run --project apps/daava uvicorn apps.daava.backend.api.app:create_app --factory --port 8000
  ```
