from __future__ import annotations

from datetime import datetime, timezone
import uuid

from agent.state import AgentState
from guardrails.redactor import SemanticRedactor
from schemas.approval_package import ApprovalPackage, DiagnosisResult, GateStatus
from schemas.playbook_schema import Playbook, PlaybookStatus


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
        package_id=f"pkg-{uuid.uuid4().hex[:8]}",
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
