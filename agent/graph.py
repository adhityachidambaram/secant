from __future__ import annotations

from datetime import datetime, timezone
import uuid

from agent.diagnoser import run_diagnose
from agent.gate import build_approval_package
from agent.investigate import run_investigate
from agent.observe import run_observe
from agent.router import load_playbook
from agent.state import AgentState
from guardrails.redactor import SemanticRedactor
from harness.closure_gate import check_evidence_closure
from harness.cycle_detector import CycleDetector, StagnationError
from harness.manifest_lock import verify_manifest_lock
from harness.plan_auditor import PlanAuditor
from schemas.approval_package import ApprovalPackage
from schemas.incident_bundle import IncidentBundle
from schemas.reasoning_trace import ReasoningTrace, TraceStep
from telemetry.usage_tracker import UsageTracker
from tools.connectors import CONNECTOR_REGISTRY
from tools.readonly_proxy import ReadOnlyToolProxy


def run_secant(bundle: IncidentBundle) -> tuple[ApprovalPackage, ReasoningTrace, AgentState]:
    verify_manifest_lock(CONNECTOR_REGISTRY, overrides=bundle.manifest_overrides)

    redactor = SemanticRedactor()
    redacted_signal = bundle.signal.model_copy(
        update={
            "title": redactor.redact_text(bundle.signal.title),
            "description": redactor.redact_text(bundle.signal.description),
        }
    )
    bundle = bundle.model_copy(update={"signal": redacted_signal})
    proxy = ReadOnlyToolProxy(bundle=bundle, redactor=redactor)
    cycle_detector = CycleDetector()
    auditor = PlanAuditor()
    tracker = UsageTracker()
    state = AgentState(bundle=bundle)

    state.observe = run_observe(bundle)
    state.steps.append(
        TraceStep(
            step_index=1,
            phase="observe",
            action=f"classified:{state.observe.failure_class}",
            notes=state.observe.rationale,
            timestamp=datetime.now(timezone.utc),
        )
    )

    state.playbook = load_playbook(state.observe.failure_class)
    state.steps.append(
        TraceStep(
            step_index=2,
            phase="route",
            action=f"loaded_playbook:{state.playbook.class_id}",
            timestamp=datetime.now(timezone.utc),
        )
    )

    if not state.observe.is_false_alarm:
        try:
            for _ in range(3):
                run_investigate(state, proxy, cycle_detector, auditor, tracker)
                diagnosis = run_diagnose(state)
                closure = check_evidence_closure(
                    hypotheses=state.hypotheses,
                    unverified_claim_count=len(state.unverified_claims),
                    uninspected_upstream_nodes=[],
                    tool_failures=state.tool_failures,
                    loopback_count=state.loopback_count,
                )
                if closure.passed or not closure.needs_loopback:
                    break
                state.loopback_count += 1
                tracker.record_loopback()
        except StagnationError as exc:
            state.steps.append(
                TraceStep(
                    step_index=len(state.steps) + 1,
                    phase="investigate",
                    action="stagnation_inconclusive",
                    notes=str(exc),
                    timestamp=datetime.now(timezone.utc),
                )
            )
            diagnosis = run_diagnose(state)
            diagnosis.root_cause_summary = f"INCONCLUSIVE: {exc}"
    else:
        diagnosis = run_diagnose(state)

    package = build_approval_package(state, diagnosis, redactor)
    state.steps.append(
        TraceStep(
            step_index=len(state.steps) + 1,
            phase="gate",
            action=f"halted:{package.gate_status.value}",
            timestamp=datetime.now(timezone.utc),
        )
    )

    trace = ReasoningTrace(
        trace_id=f"trace-{uuid.uuid4().hex[:8]}",
        bundle_id=bundle.bundle_id,
        steps=state.steps,
        audit_log=auditor.entries,
        usage=tracker.finalize(),
        snapshots={"package_id": package.package_id},
    )
    return package, trace, state
