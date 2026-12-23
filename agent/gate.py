from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json

from agent.state import AgentState
from guardrails.redactor import SemanticRedactor
from schemas.approval_package import ApprovalPackage, DiagnosisResult, GateStatus
from schemas.playbook_schema import Playbook, PlaybookStatus


DECISIONS = ("approve", "reject", "send_back")


class StalePlan(Exception):
    """The package changed after the reviewer read it."""


def _digest(*parts) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def plan_hash_of(package: ApprovalPackage) -> str:
    """What the engineer approves: root cause, Court verdict and proposed change. Ids and times are left out."""
    rem = package.remediation_recommendation.model_dump() if package.remediation_recommendation else None
    court = {k: (package.court or {}).get(k) for k in ("root", "verdict", "band")}
    return _digest(package.bundle_id, package.diagnosis.root_cause_summary, court, rem)


def record_decision(package: ApprovalPackage, decision: str, reviewer: str, reason: str, plan_hash: str) -> dict:
    """The human gate. Approve, reject or send back, bound to the plan hash. Nothing is ever applied by the agent."""
    if decision not in DECISIONS:
        raise ValueError(f"decision must be one of {DECISIONS}")
    if not reviewer.strip():
        raise ValueError("a decision needs the reviewer's name")
    if plan_hash != package.plan_hash:
        raise StalePlan("the package changed after it was read; read it again before deciding")
    return dict(decision=decision, reviewer=reviewer, reason=reason, plan_hash=plan_hash, package_id=package.package_id,
                note="Secant applies nothing. An approved plan is carried out by the engineer outside the agent.")


def build_approval_package(
    state: AgentState,
    diagnosis: DiagnosisResult,
    redactor: SemanticRedactor,
) -> ApprovalPackage:
    assert state.observe is not None
    assert state.playbook is not None

    draft_pb = None
    if state.playbook.is_fallback:
        draft = Playbook(
            class_id=f"draft_{state.bundle.bundle_id}",
            name=f"Draft Playbook for {state.bundle.signal.title}",
            description="Auto-generated draft playbook from fallback investigation.",
            status=PlaybookStatus.PROPOSED_NOT_APPLIED,
            min_independent_sources=3,
            confidence_cap=0.40,
            is_fallback=False,
        )
        draft_pb = draft.model_dump(mode="json")

    return ApprovalPackage(
        package_id=f"pkg-{_digest(state.bundle.bundle_id, diagnosis.root_cause_summary)[:12]}",
        bundle_id=state.bundle.bundle_id,
        generated_at=datetime.now(timezone.utc),
        gate_status=GateStatus.PENDING_HUMAN_APPROVAL,
        observe=state.observe,
        diagnosis=diagnosis,
        remediation_recommendation=None,
        proposed_draft_playbook=draft_pb,
        redaction_summary=redactor.summary(),
        injection_flags=sorted(set(state.injection_flags)),
    )
