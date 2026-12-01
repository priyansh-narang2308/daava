# Guard Model Decision Record (DECISION-02 / DAAVA-036)

**Status:** Decided & Approved (`APPROVAL-B`, 2026-12-01)  
**Requirement:** REQ-11 — *"Guard model validation: A guard model checks every message before it goes out."* (`docs/competition/OFFICIAL_PROBLEM_STATEMENTS.md`)

---

## Options Evaluated Under Zero-Spend Policy ($0)

1. **`Qwen/Qwen3Guard-Gen-4B` (Serverless-only in our setup):**
   - Requires SIE Serverless (`$24.39 / 1M` checks) or CUDA SGLang, conflicting with the `$0` local-only constraint.
2. **`Qwen/Qwen3Guard-Gen-0.6B` / `ibm-granite/granite-guardian-3.0-2b` (local `sie-server`):**
   - Configured in `sie_server` with `SGLangGenerationAdapter` (CUDA-oriented; not verified on Apple MPS in `.sie-local`).
3. **Local Ollama LLM (`qwen3.5:2b` or `gemma4:e2b`) + deterministic verifier:**
   - Zero download, already on disk, but slower per-reply generation latency and not a dedicated SIE guard model.
4. **`fastino/gliguard-LLMGuardrails-300M` (local SIE `GLiNER2ClassificationAdapter`) + deterministic verifier (SELECTED):**
   - **Why:** Native SIE guard classifier (`classification_task: prompt_safety`, labels `["safe", "unsafe"]`, `positive_label: unsafe`) running inside `.sie-local` on Apple MPS at `$0` spend (`remote="forbid"`).
   - **Boundary (honest limitation):** `gliguard-LLMGuardrails-300M` is a prompt-safety / harmful-content classifier, NOT a financial or PII verifier.
   - **Combined Architecture (`DAAVA-037`):**
     1. **SIE Guard Model stage:** `SIE.classify_guard(text)` runs `fastino/gliguard-LLMGuardrails-300M`. Fails closed: only an explicit `"safe"` top label passes; `"unsafe"`, empty/malformed output, unexpected labels, or `SIEError` block the message.
     2. **Deterministic Verifier stage:** Verifies every `₹` amount and case quantity appears in the dossier, blocks payment-promise phrases (`"pakka"`, `"guaranteed"`, `"will be paid"`, etc.), and blocks leaked Indian IDs/mobile numbers via `kit.india.find_pii`.
     3. **Final verdict:** `GuardLabel.SAFE` is returned **only when both stages pass**.

---

## Execution & Evidence Plan
- Download `fastino/gliguard-LLMGuardrails-300M` (rev `4c03acfe6fcef7bb806d0ae721742d593ddba387`) into `.sie-local/hf-cache` (user approved).
- Smoke-test on `127.0.0.1:8090` for safe business replies, harmful/injection-shaped prompts, and Hinglish/Devanagari replies.
- Record observed local latencies and behavior honestly in `IMPLEMENTATION_PROGRESS.md`.
