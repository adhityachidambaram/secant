from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ClaimFrame(BaseModel):
    """Typed claim frame emitted by Diagnoser LLM; Python injects verbatim values."""

    model_config = ConfigDict(extra="forbid")

    claim_id: str
    claim_type: Literal["entity_state", "metric_delta", "timeline_order", "schema_diff", "config_mismatch"]
    subject_evidence_id: str
    subject_path: str
    relation: str
    object_evidence_id: str | None = None
    object_path: str | None = None
    summary_template: str = "{subject} {relation} {object}"


class RenderedClaim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claim_id: str
    claim_type: str
    verified: bool
    status: Literal["VERIFIED", "UNVERIFIED"]
    rendered_text: str
    cited_evidence_ids: list[str] = Field(default_factory=list)
    failure_reason: str | None = None
