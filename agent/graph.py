from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json

from agent.court import remediation, run_court
from agent.diagnoser import run_diagnose
from agent.gate import build_approval_package, plan_hash_of
from agent.investigate import run_investigate
from agent.observe import run_observe
from agent.router import load_playbook
from agent.state import AgentState
from guardrails.redactor import SemanticRedactor
from harness.closure_gate import check_evidence_closure
from harness.cycle_detector import CycleDetector, StagnationError
from harness.manifest_lock import verify_manifest_lock
from harness.plan_auditor import PlanAuditor
from schemas.approval_package import ApprovalPackage, ConfidenceBand, RemediationRecommendation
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

    # The Court decides: it is the only part allowed to name a cause, and the team pipeline's own score never outranks it.
    court_summary, court_pkg, court_folder = {}, {}, None
    try:
        court_summary, court_pkg, court_folder = run_court(bundle)
    except Exception as exc:  # the Court failing is evidence too; it never stops the package
        court_summary = {"error": f"{type(exc).__name__}: {exc}"[:300]}
    diagnosis = merge_court(diagnosis, court_summary, state.observe.is_false_alarm)
    state.steps.append(TraceStep(step_index=len(state.steps) + 1, phase="diagnose",
                                 action=f"court:{court_summary.get('verdict')}:{court_summary.get('root')}",
                                 notes=str(court_summary.get("why", court_summary.get("error", "")))[:300],
                                 timestamp=datetime.now(timezone.utc)))
    package = build_approval_package(state, diagnosis, redactor)
    rem = None
    if court_pkg and court_folder is not None and not state.observe.is_false_alarm:
        try:
            r = remediation(court_folder, court_pkg)
            rem = RemediationRecommendation(
                target_file=r.get("file"), proposed_change=f"{r.get('summary', '')}\n{r.get('patch') or ''}".strip() or "escalate",
                risks=[str(x) for x in r.get("risks") or []], blast_radius=", ".join(map(str, r.get("impacted") or [])) or "unknown",
                validation_plan=[str(r.get("validation"))] if r.get("validation") else [], rollback_plan=str(r.get("rollback") or "nothing applied; nothing to roll back"))
        except Exception as exc:
            court_summary["remedy_error"] = f"{type(exc).__name__}: {exc}"[:200]
    package = package.model_copy(update={"court": court_summary, "remediation_recommendation": rem})
    package = package.model_copy(update={"plan_hash": plan_hash_of(package)})
    state.steps.append(
        TraceStep(
            step_index=len(state.steps) + 1,
            phase="gate",
            action=f"halted:{package.gate_status.value}",
            timestamp=datetime.now(timezone.utc),
        )
    )

    chain_steps(state.steps)
    trace = ReasoningTrace(
        trace_id=f"trace-{hashlib.sha256(json.dumps([bundle.bundle_id, package.plan_hash]).encode()).hexdigest()[:12]}",
        bundle_id=bundle.bundle_id,
        steps=state.steps,
        audit_log=auditor.entries,
        usage=tracker.finalize(),
        snapshots={"package_id": package.package_id},
    )
    return package, trace, state


_ORDER = {"LOW": 0, "MEDIUM": 1, "HIGH": 2}


def merge_court(diagnosis, court: dict, false_alarm: bool):
    """The Court's verdict wins when it named a cause at MEDIUM or HIGH. Otherwise the team pipeline's answer stays,
    but its band can never be above the Court's: no code test supports it."""
    if false_alarm or not court or court.get("error"):
        return diagnosis
    band = court.get("band") or "LOW"
    upd = {}
    if court.get("root") and band in ("MEDIUM", "HIGH") and court.get("verdict") in ("ROOT_CAUSE", "LIKELY_CAUSE"):
        upd.update(root_cause_summary=f"Court: {court.get('why') or court.get('root')}", confidence_score=float(court.get("confidence") or 0),
                   confidence_band=ConfidenceBand(band))
    elif _ORDER[diagnosis.confidence_band.value] > _ORDER[band]:
        upd.update(confidence_band=ConfidenceBand(band), confidence_score=min(diagnosis.confidence_score, float(court.get("confidence") or 0.45)))
    miss = list(diagnosis.missing_evidence) + [m for m in court.get("missing_evidence") or [] if m not in diagnosis.missing_evidence]
    upd["missing_evidence"] = miss
    return diagnosis.model_copy(update=upd)


def chain_steps(steps) -> None:
    """Hash-chain the trace: each step carries the hash of the one before, so an edited trace no longer verifies."""
    prev = "0" * 64
    for st in steps:
        st.prev_hash = prev
        body = json.dumps([st.step_index, st.phase, st.action, st.tool_name, st.args_hash, st.evidence_ids, st.notes, prev], default=str)
        st.step_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()
        prev = st.step_hash
