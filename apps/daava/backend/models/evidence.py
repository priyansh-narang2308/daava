"""Evidence references (used by DAAVA-010 onward; listed under DAAVA-012).

Every value Daava decides on points back to where it came from: a document
(by id and SHA-256), a page, a character span and the quoted text. When a
model produced the value (an SIE extractor, reranker or transcriber), the
provenance records which model and where it ran, so the dossier can say
"read by urchade/gliner_multi_pii-v1 on the local SIE server" and an audit can
confirm nothing went to a paid or remote endpoint.
"""
from __future__ import annotations

import hashlib
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, model_validator


def sha256_hex(data: bytes | str) -> str:
    return hashlib.sha256(data.encode("utf-8") if isinstance(data, str) else data).hexdigest()


class Source(str, Enum):
    DOCUMENT = "document"      # read deterministically from a file or message (regex, CSV column)
    SIE_MODEL = "sie_model"    # produced by an SIE model (extract / score / transcribe)
    KAPSO = "kapso"            # supplied by Kapso (e.g. its voice-note transcript)
    HUMAN = "human"            # typed or confirmed by a person (clarification answer, approver edit)


class Provenance(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    source: Source = Source.DOCUMENT
    model: str | None = None            # e.g. "BAAI/bge-m3"; required for SIE_MODEL
    served_by: str | None = None        # SIE response request.served_by, e.g. "local"
    score: float | None = None          # model confidence/score, never money
    actor_id: str | None = None         # required for HUMAN

    @model_validator(mode="after")
    def _complete(self) -> Provenance:
        if self.source is Source.SIE_MODEL and not (self.model and self.served_by):
            raise ValueError("SIE provenance needs the model id and served_by")
        if self.source is Source.HUMAN and not self.actor_id:
            raise ValueError("human provenance needs actor_id")
        return self


class EvidenceRef(BaseModel):
    """Points at the exact text a value came from."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    doc_id: str = Field(min_length=1)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    quote: str = Field(min_length=1)
    page: int | None = Field(default=None, ge=1)
    char_start: int | None = Field(default=None, ge=0)
    char_end: int | None = Field(default=None, ge=0)
    provenance: Provenance = Provenance()

    @model_validator(mode="after")
    def _span(self) -> EvidenceRef:
        if (self.char_start is None) != (self.char_end is None):
            raise ValueError("char_start and char_end go together")
        if self.char_start is not None and self.char_end <= self.char_start:
            raise ValueError("char_end must be after char_start")
        if self.char_start is not None and self.char_end - self.char_start != len(self.quote):
            raise ValueError("quote length must match the char span")
        return self

    @classmethod
    def from_text(cls, doc_id: str, text: str, quote: str, *, page: int | None = None,
                  provenance: Provenance | None = None) -> EvidenceRef:
        """Build a reference by locating `quote` in `text`; raises if it is not there."""
        start = text.find(quote)
        if start < 0:
            raise ValueError(f"quote not found in document {doc_id}")
        return cls(doc_id=doc_id, sha256=sha256_hex(text), quote=quote, page=page,
                   char_start=start, char_end=start + len(quote), provenance=provenance or Provenance())

    def matches(self, text: str) -> bool:
        """True when `text` is the referenced document and the span still holds the quote."""
        if sha256_hex(text) != self.sha256:
            return False
        if self.char_start is None:
            return self.quote in text
        return text[self.char_start:self.char_end] == self.quote
