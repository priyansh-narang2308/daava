"""Structured JSON Schema definitions and exporter (DAAVA-014, REQ-13).

Exports canonical JSON Schema drafts from Pydantic v2 models into `apps/daava/schemas/*.json`
and validates live emitted dossiers (`ClaimDossier`), `Claim`, `InboundMessage`, and
`OutboundMessage` payloads.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from .claim import Claim, ClaimStatus
from .message import InboundMessage, OutboundMessage

DEFAULT_SCHEMA_DIR = Path(__file__).resolve().parents[2] / "schemas"


class DossierMatchCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku: str = Field(min_length=1)
    exact_alias: str | None = None
    phrase: str = ""
    alias: str = ""
    bge_m3_cosine: float
    cosine_on_phrase: float
    reranker_logit: float | None = None
    ranks: dict[str, int] = Field(default_factory=dict)


class DossierSkuMatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    outcome: str = Field(min_length=1)
    reason: str = Field(min_length=1)
    candidates: list[DossierMatchCandidate] = Field(default_factory=list)


class DossierSku(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1)
    name: str = Field(min_length=1)
    match: DossierSkuMatch | None = None


class DossierParty(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    matched_by: str = Field(min_length=1)


class DossierScheme(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    title: str = Field(min_length=1)


class DossierClarification(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question_for: str = Field(min_length=1)
    answer: str = Field(min_length=1)


class DossierQuantity(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claimed: int | None = Field(default=None, ge=0)
    eligible: int = Field(ge=0)
    excess: int = Field(ge=0)


class DossierEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    doc: str = Field(min_length=1)
    quote: str
    page: int | None = None
    source: str = Field(min_length=1)
    model: str | None = None
    served_by: str | None = None
    score: float | None = None


class DossierRule(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rule: str = Field(min_length=1)
    outcome: str = Field(min_length=1)
    code: str = Field(min_length=1)
    params: dict[str, Any] = Field(default_factory=dict)
    evidence: list[DossierEvidence] = Field(default_factory=list)


class DossierApproval(BaseModel):
    model_config = ConfigDict(extra="forbid")

    approval_id: str = Field(min_length=1)
    approver: str = Field(min_length=1)
    dossier_version: int = Field(ge=1)
    at: str | None = None


class DossierRejection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    approver: str = Field(min_length=1)
    reason: str = Field(min_length=1)
    dossier_version: int = Field(ge=1)
    at: str | None = None


class DossierRuleExplanation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rule: str = Field(min_length=1)
    code: str = Field(min_length=1)
    outcome: str = Field(min_length=1)
    en: str = Field(min_length=1)
    localized: str = Field(min_length=1)
    quotes: list[str] = Field(default_factory=list)
    invoice_lines: list[str] = Field(default_factory=list)


class DossierExplanations(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language: str = Field(min_length=1)
    summary_en: str = Field(min_length=1)
    summary_localized: str = Field(min_length=1)
    by_rule: list[DossierRuleExplanation] = Field(default_factory=list)


class ClaimDossier(BaseModel):
    """Canonical JSON schema for an accountant-ready claim dossier."""

    model_config = ConfigDict(extra="forbid")

    claim_id: str = Field(min_length=1)
    version: int = Field(ge=1)
    status: ClaimStatus
    approval_level: str | None = None
    party: DossierParty
    scheme: DossierScheme
    sku: DossierSku
    clarification: DossierClarification | None = None
    quantity: DossierQuantity
    amount: str = Field(pattern=r"^-?\d+(?:\.\d{1,2})?$")
    held_amount: str = Field(pattern=r"^-?\d+(?:\.\d{1,2})?$")
    rules: list[DossierRule] = Field(default_factory=list)
    evidence: list[DossierEvidence] = Field(default_factory=list)
    invoice_lines: list[str] = Field(default_factory=list)
    explanations: DossierExplanations | None = None
    approval: DossierApproval | None = None
    rejection: DossierRejection | None = None


SCHEMA_MODELS: dict[str, type[BaseModel]] = {
    "claim": Claim,
    "claim_dossier": ClaimDossier,
    "inbound_message": InboundMessage,
    "outbound_message": OutboundMessage,
}


def render_schema_json(model: type[BaseModel]) -> str:
    return json.dumps(model.model_json_schema(), ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def export_schemas(out_dir: Path | None = None) -> list[Path]:
    target = out_dir or DEFAULT_SCHEMA_DIR
    target.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for name, model in SCHEMA_MODELS.items():
        path = target / f"{name}.schema.json"
        path.write_text(render_schema_json(model), encoding="utf-8")
        written.append(path)
    return written


if __name__ == "__main__":
    for p in export_schemas():
        print(p)
