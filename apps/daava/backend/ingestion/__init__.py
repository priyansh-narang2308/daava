"""Daava Multimodal Ingestion Pipeline.

Handles raw business input streams:
- PDF Scheme Circulars (Docling structured markdown conversion)
- Camera Challans & Receipts (GLM-OCR text and bounding box extraction)
- ERP Sales & Purchase Ledgers (Tally / Busy CSV parsing)
- WhatsApp Voice Notes (Whisper Turbo audio transcription)
- WhatsApp Text & Chits (Hinglish/Hindi colloquial normalization)
- Consented Call Transcripts (Verbal commitment parsing)
"""
