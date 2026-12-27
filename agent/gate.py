"""The human gate. A package is only ever approved, rejected or sent back by a person; there is no applied state."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from typing import Any

from agent.remediator import build_remediation_recommendation
from agent.state import AgentState
from guardrails.redactor import SemanticRedactor
from schemas.approval_package import ApprovalPackage, DiagnosisResult, GateStatus
from schemas.evidence import EvidenceRecord
from schemas.playbook_schema import Playbook, PlaybookStatus


DECISIONS = ("approve", "reject", "send_back")
_VOLATILE = {"plan_hash", "generated_at", "collected_at", "occurred_at", "seconds"}


class StalePlan(Exception):
    """The package changed after the reviewer read it."""


def _digest(*parts) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def _without_times(value):
    """Everything except when it was written down: the same incident read twice gives the same hash."""
    if isinstance(value, dict):
        return {k: _without_times(v) for k, v in value.items() if k not in _VOLATILE}
    return [_without_times(v) for v in value] if isinstance(value, list) else value


def plan_hash_of(package: ApprovalPackage) -> str:
    """What the engineer approves: every field of the package, and through the evidence digest every piece of evidence."""
    return _digest(_without_times(package.model_dump(mode="json")))


def evidence_digest(store: dict[str, EvidenceRecord]) -> str:
    return _digest(_without_times({k: v.model_dump(mode="json") for k, v in sorted(store.items())}))


def record_decision(package: ApprovalPackage, decision: str, reviewer: str, reason: str, plan_hash: str) -> dict:
    """The human gate. Approve, reject or send back, bound to the plan hash. Nothing is ever applied by the agent."""
    if decision not in DECISIONS:
        raise ValueError(f"decision must be one of {DECISIONS}")
    if not reviewer.strip():
        raise ValueError("a decision needs the reviewer's name")
    if not reason.strip():
        raise ValueError("a decision needs a reason")
    if not plan_hash == package.plan_hash == plan_hash_of(package):  # recomputed: an edited package keeps its old stored hash
        raise StalePlan("the package changed after it was read; read it again before deciding")
    return dict(decision=decision, reviewer=reviewer.strip(), reason=reason.strip(), plan_hash=plan_hash, package_id=package.package_id,
                at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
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
        remediation_recommendation=build_remediation_recommendation(state, diagnosis),
        proposed_draft_playbook=draft_pb,
        redaction_summary=redactor.summary(),
        injection_flags=sorted(set(state.injection_flags)),
    )


_VALID_DECISIONS = {"approve", "reject", "request_further_investigation"}


def record_human_decision(
    package: ApprovalPackage,
    decision: str,
    reviewer: str,
    notes: str = "",
) -> dict[str, Any]:
    """Record a human reviewer's gate decision without executing any remediation."""
    if decision not in _VALID_DECISIONS:
        raise ValueError(f"Invalid decision {decision!r}; expected one of {sorted(_VALID_DECISIONS)}")
    return {
        "package_id": package.package_id,
        "bundle_id": package.bundle_id,
        "decision": decision,
        "reviewer": reviewer,
        "notes": notes,
        "executed": False,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
    }
