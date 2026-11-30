"""Daava Superlinked Inference Engine (SIE) Integration Layer.

Coordinates specialist small models across four primitives:
- /extract: Whisper Turbo (speech), GLM-OCR (documents), GLiNER (zero-shot NER)
- /encode: BGE-M3 (dense + learned-sparse hybrid embeddings)
- /score: Qwen3-Reranker-4B / 0.6B (cross-encoder relevance ranking)
- /generate: Qwen3Guard (outbound safety), Qwen3.5-4B / GLM-5.3-Flash (tool calling)
Includes request-level token estimation, response telemetry, and $20 budget enforcement.
"""
