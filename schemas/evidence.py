from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class TaintLevel(StrEnum):
    TRUSTED_METADATA = "trusted_metadata"
    UNTRUSTED_EXTERNAL = "untrusted_external"


class HypothesisStatus(StrEnum):
    OPEN = "OPEN"
    CONFIRMED = "CONFIRMED"
    REFUTED = "REFUTED"
    INCONCLUSIVE = "INCONCLUSIVE"


class EvidenceRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_id: str
    source: str
    tool_name: str
    collected_at: datetime
    taint: TaintLevel = TaintLevel.UNTRUSTED_EXTERNAL
    redacted: bool = False
    injection_flagged: bool = False
    injection_notes: list[str] = Field(default_factory=list)
    payload: dict[str, Any] = Field(default_factory=dict)
    raw_snippet: str = ""
    sha256: str = ""


class ToolFailure(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str
    tool_name: str
    reason: str
    occurred_at: datetime


class HypothesisRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hypothesis_id: str
    statement: str
    check: str | None = None
    status: HypothesisStatus = HypothesisStatus.OPEN
    supporting_evidence_ids: list[str] = Field(default_factory=list)
    refuting_evidence_ids: list[str] = Field(default_factory=list)
    notes: str = ""
