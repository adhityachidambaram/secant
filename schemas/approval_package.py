from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from schemas.evidence import HypothesisRecord, ToolFailure
from schemas.p2 import AttributionReport


class GateStatus(StrEnum):
    PENDING_HUMAN_APPROVAL = "pending_human_approval"


class ConfidenceBand(StrEnum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class ObserveResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_false_alarm: bool
    grouped_alert_ids: list[str] = Field(default_factory=list)
    failure_class: str
    severity: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]
    first_affected_component: str
    rationale: str


class DiagnosisResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    symptom_summary: str
    root_cause_summary: str
    earliest_divergent_node: str | None = None
    causal_chain: list[str] = Field(default_factory=list)
    verified_claims: list[dict[str, Any]] = Field(default_factory=list)
    unverified_claims: list[dict[str, Any]] = Field(default_factory=list)
    hypotheses: list[HypothesisRecord] = Field(default_factory=list)
    confidence_score: float = Field(ge=0.0, le=1.0)
    confidence_band: ConfidenceBand
    missing_evidence: list[str] = Field(default_factory=list)
    tool_failures: list[ToolFailure] = Field(default_factory=list)


class RemediationRecommendation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_repo: str | None = None
    target_file: str | None = None
    proposed_change: str
    risks: list[str] = Field(default_factory=list)
    blast_radius: str
    validation_plan: list[str] = Field(default_factory=list)
    rollback_plan: str


class ApprovalPackage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    package_id: str
    bundle_id: str
    generated_at: datetime
    gate_status: GateStatus = GateStatus.PENDING_HUMAN_APPROVAL
    observe: ObserveResult
    diagnosis: DiagnosisResult
    remediation_recommendation: RemediationRecommendation | None = None
    proposed_draft_playbook: dict[str, Any] | None = None
    redaction_summary: dict[str, int] = Field(default_factory=dict)
    injection_flags: list[str] = Field(default_factory=list)
    p2_attribution: AttributionReport | None = None
    # The Court's verdict: the only part allowed to name a cause; every test result per suspect is kept.
    court: dict[str, Any] | None = None
    # Hash of what the engineer approves; a decision on an older hash is refused (agent/gate.py record_decision).
    plan_hash: str | None = None
