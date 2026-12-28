from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from schemas.court_package import CourtPackage
from schemas.evidence import HypothesisRecord, ToolFailure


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


class RemedyStep(BaseModel):
    """One action for a person, with its reverse. Never executed by Secant."""

    model_config = ConfigDict(extra="forbid")

    cause: str
    kind: str
    action: str
    reverse: str
    patch: str | None = None
    reverse_patch: str | None = None
    file: str | None = None


class RiskEstimate(BaseModel):
    """Counted, not guessed: one point per stated reason."""

    model_config = ConfigDict(extra="forbid")

    level: Literal["LOW", "MEDIUM", "HIGH"]
    score: int = Field(ge=0)
    reasons: list[str] = Field(default_factory=list)


class ReplayCheck(BaseModel):
    """The proposed query, run on the read-only copy before anybody applies it."""

    model_config = ConfigDict(extra="forbid")

    method: str
    result: float | None = None
    reference: float | None = None
    gap_closed_pct: int | None = None
    passes: bool
    why: str | None = None


class RemediationRecommendation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["PROPOSED_NOT_APPLIED"] = "PROPOSED_NOT_APPLIED"
    impact: dict[str, Any] = Field(default_factory=dict)
    target_repo: str | None = None
    target_file: str | None = None
    proposed_change: str
    only_if: str | None = None
    steps: list[RemedyStep] = Field(default_factory=list)
    keeps: list[str] = Field(default_factory=list)
    risk: RiskEstimate | None = None
    replay: ReplayCheck | None = None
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
    # The Court's verdict: the only part allowed to name a cause; every test result per suspect is kept.
    court: dict[str, Any] | None = None
    # 1: diagnosis only, the remedy stays null. 2: a remedy was prepared for a person to approve.
    scope_level: int = Field(default=1, ge=1, le=2)
    # Hash over the evidence store written beside this package, so the approval covers the evidence too.
    evidence_digest: str | None = None
    # Hash of what the engineer approves; a decision on an older hash is refused (agent/gate.py record_decision).
    plan_hash: str | None = None
    # The alert as it reached Secant, before anything was concluded: what the engineer was first told.
    initial_signal: dict[str, Any] | None = None
    # How much of what the diagnosis says rests on evidence: claims checked against evidence, claims not checked, and evidence that was missing.
    evidence_status: dict[str, Any] = Field(default_factory=dict)
    # Why the remedy is proposed, in one sentence that names the cause and the evidence ids it rests on; None without a remedy.
    justification: str | None = None
    # Tool calls made while investigating, and how many of them the read-only proxy refused.
    tool_calls: dict[str, int] = Field(default_factory=dict)

    @field_validator("court")
    @classmethod
    def _keeps_the_contract(cls, value: dict[str, Any] | None) -> dict[str, Any] | None:
        if value is not None:
            CourtPackage.model_validate(value)
        return value
