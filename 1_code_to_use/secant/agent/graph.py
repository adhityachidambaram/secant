"""One incident from alert to approval package: observe, route, investigate, diagnose, hold court, package, stop.

The run always ends at the human gate. The Court is the only part allowed to name a cause; the rest gathers and checks evidence."""
from __future__ import annotations

import hashlib
import json

from agent.court import NOT_RUN, Hearing, hold_court
from agent.diagnoser import run_diagnose
from agent.gate import build_approval_package, evidence_digest, justification, plan_hash_of
from agent.investigate import Toolbox, run_investigate, uninspected_upstream
from agent.observe import run_observe
from agent.router import load_playbook
from agent.state import AgentState, Listener
from guardrails.injection_guard import shown
from guardrails.redactor import SemanticRedactor
from harness.budgets import load_budgets, scope_level
from harness.closure_gate import check_evidence_closure
from harness.cycle_detector import CycleDetector, StagnationError
from harness.manifest_lock import verify_manifest_lock
from harness.replay import step_digest
from schemas.approval_package import ApprovalPackage, ConfidenceBand, DiagnosisResult, ObserveResult, RemediationRecommendation
from schemas.incident_bundle import IncidentBundle
from schemas.reasoning_trace import ReasoningTrace, TraceStep
from secant_court.books import BOOKS
from secant_court.say import listed, name
from telemetry.usage_tracker import UsageTracker
from tools.connectors import CONNECTOR_REGISTRY
from tools.readonly_proxy import ReadOnlyToolProxy

_ORDER = {"LOW": 0, "MEDIUM": 1, "HIGH": 2}
_SEVERITY = {"SEV1": "CRITICAL", "SEV2": "HIGH"}
_SEVERITY_ORDER = ("INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL")
_NOTE_LIMIT = 300


def chosen_remedy(court_remedy: RemediationRecommendation | None, template: RemediationRecommendation | None) -> RemediationRecommendation | None:
    """Secant's own fix first; the team's template (agent/remediator.py) only where the Court has no fix to offer.
    The Court prepares a remedy only at level 2. When it ran and found no fix it can stand behind (an escalation: no step, no target),
    the template is shown instead, marked as not executed, with the Court's open questions as the condition for using it.
    No remedy at level 1, none when the Court did not run, and none where the template itself declines (a false alarm, an undetermined cause)."""
    if court_remedy is None:
        return None
    if court_remedy.steps or court_remedy.target_file:
        return court_remedy
    if template is None:
        return None
    return template.model_copy(update={"target_file": None, "target_repo": None, "only_if": " ".join([court_remedy.proposed_change, *court_remedy.validation_plan]).strip()})


def run_secant(bundle: IncidentBundle, listen: Listener | None = None, level: int | None = None) -> tuple[ApprovalPackage, ReasoningTrace, AgentState]:
    """level: 1 diagnoses and stops, 2 also prepares a remedy for a person to approve. listen hears each step as it happens."""
    verify_manifest_lock(CONNECTOR_REGISTRY, overrides=bundle.manifest_overrides)
    budgets, redactor = load_budgets(), SemanticRedactor()
    level = level or scope_level()
    bundle = _redacted(bundle, redactor)
    tracker = UsageTracker(budgets)
    box = Toolbox(ReadOnlyToolProxy(bundle=bundle, redactor=redactor), CycleDetector(budgets["duplicate_tool_call_limit"], budgets["stagnation_step_limit"]), tracker)
    state = AgentState(bundle=bundle, listen=listen)

    unread = _observe(state, redactor)
    diagnosis = run_diagnose(state) if state.observe.is_false_alarm else _investigate(state, box, budgets["max_loopbacks"])
    hearing = hold_court(bundle, redactor, listen, level, quiet=state.observe.is_false_alarm)
    _record_hearing(state, hearing)
    tracker.metrics.court_tool_calls = (hearing.summary.get("usage") or {}).get("tool_calls", 0)
    diagnosis = merge_court(diagnosis, hearing.summary, state.observe.is_false_alarm)
    initial_class = state.observe.failure_class
    state.observe = merge_observation(state.observe, hearing.summary)
    if initial_class != state.observe.failure_class:
        state.note("diagnose", "reclassified", state.observe.rationale)
    if unread:
        diagnosis = diagnosis.model_copy(update={"missing_evidence": [*diagnosis.missing_evidence, f"bundle fields not understood: {', '.join(unread)}"]})

    package = build_approval_package(state, diagnosis, redactor)
    remedy = chosen_remedy(hearing.remedy, package.remediation_recommendation)
    if remedy and remedy.only_if and not remedy.steps:
        remedy = remedy.model_copy(update={
            "proposed_change": "[NOT EXECUTED] Request more evidence before selecting a change.",
            "validation_plan": [remedy.only_if],
            "risks": ["An unverified change could conceal the original fault."],
            "rollback_plan": "No change proposed.",
        })
    package = package.model_copy(update=dict(
        court=hearing.summary, remediation_recommendation=remedy, scope_level=level, evidence_digest=evidence_digest(state.evidence_store),
        justification=justification(diagnosis, remedy, hearing.summary), tool_calls=dict(total=tracker.metrics.total_tool_calls, blocked=tracker.metrics.blocked_tool_calls)))
    package = package.model_copy(update={"plan_hash": plan_hash_of(package)})
    state.note("gate", f"halted:{package.gate_status.value}")
    chain_steps(state.steps)
    trace = ReasoningTrace(trace_id=f"trace-{hashlib.sha256(json.dumps([bundle.bundle_id, package.plan_hash]).encode()).hexdigest()[:12]}",
                           bundle_id=bundle.bundle_id, steps=state.steps, audit_log=box.auditor.entries, usage=tracker.finalize(),
                           snapshots={"package_id": package.package_id})
    return package, trace, state


def _redacted(bundle: IncidentBundle, redactor: SemanticRedactor) -> IncidentBundle:
    signal = bundle.signal
    clean = {"title": redactor.redact_text(signal.title), "description": redactor.redact_text(signal.description)}
    return bundle.model_copy(update={"signal": signal.model_copy(update=clean)})


def _observe(state: AgentState, redactor: SemanticRedactor) -> list[str]:
    """Classify the alert and pick its playbook. Returns the bundle fields nobody could read."""
    state.observe = run_observe(state.bundle)
    unread = [redactor.redact_text(name) for name in state.bundle.unrecognised_fields()]
    state.note("observe", f"classified:{state.observe.failure_class}",
               state.observe.rationale + (f" Bundle fields not understood and not read: {', '.join(unread)}." if unread else ""))
    state.playbook = load_playbook(state.observe.failure_class)
    state.note("route", f"loaded_playbook:{state.playbook.class_id}")
    return unread


def _investigate(state: AgentState, box: Toolbox, max_loopbacks: int) -> DiagnosisResult:
    """Investigate, diagnose, and go back for what is still open, a bounded number of times and only while new evidence turns up."""
    try:
        while True:
            found = run_investigate(state, box)
            diagnosis = run_diagnose(state)
            skipped = uninspected_upstream(state)
            closure = check_evidence_closure(hypotheses=state.hypotheses, unverified_claim_count=len(state.unverified_claims), uninspected_upstream_nodes=skipped,
                                             tool_failures=state.tool_failures, loopback_count=state.loopback_count, max_loopbacks=max_loopbacks)
            if not closure.needs_loopback or not found:
                break
            state.loopback_count += 1
            box.tracker.record_loopback()
            state.note("investigate", "loop_back", "; ".join(closure.reasons)[:_NOTE_LIMIT])
    except StagnationError as exc:
        state.note("investigate", "stagnation_inconclusive", str(exc))
        diagnosis = run_diagnose(state).model_copy(update={"root_cause_summary": f"INCONCLUSIVE: {exc}"})
        skipped = uninspected_upstream(state)
    if skipped:
        diagnosis.missing_evidence.append(f"{len(skipped)} step(s) above the alert were not inspected")
    return diagnosis


def _record_hearing(state: AgentState, hearing: Hearing) -> None:
    """Put every step the Court took into the one hash-chained trace. Text that reads like an instruction is not repeated."""
    for step in hearing.steps:
        action = ":".join(str(step[k]) for k in ("step", "suspect", "test", "result", "verdict") if step.get(k))
        text = str(step.get("why") or step.get("detail") or step.get("explained_by") or "; ".join(map(str, step.get("found") or [])))
        state.steps.append(_court_step(state, action, shown(text)[:_NOTE_LIMIT], step.get("evidence")))
    s = hearing.summary
    state.note("diagnose", f"court:{s.get('verdict')}:{s.get('root')}", str(s.get("why") or s.get("error") or "")[:_NOTE_LIMIT])


def _court_step(state: AgentState, action: str, notes: str, evidence: str | None) -> TraceStep:
    return TraceStep(step_index=len(state.steps) + 1, phase="diagnose", action=action, notes=notes, evidence_ids=[evidence] if evidence else [],
                     timestamp=state.steps[-1].timestamp)


def describe_lead(lead: dict) -> str:
    where = f" in {lead['file']}" if lead.get("file") else ""
    return f"{name(f"{lead['kind']}:{lead['id']}")}{where}: {lead['summary']}"


def _needed_as_well(court: dict) -> str:
    """The other causes without which the total does not come back."""
    needed = [name(s) for s in court.get("causes") or [] if s != court.get("root")]
    return f". The full repair also needs {listed(needed)}" if needed else ""


_DOUBTS = ("REPORT_AND_LEDGER_DISAGREE", "LEDGER_MAY_REPEAT_THE_REPORT", "TOTAL_AGREES_PARTS_DO_NOT", "NOTHING_TO_COMPARE", "ONLY_AN_ALERT")


def merge_court(diagnosis: DiagnosisResult, court: dict, false_alarm: bool) -> DiagnosisResult:
    """The Court's verdict wins when it named a cause at MEDIUM or HIGH. Below that, a change or dependency it named is shown as an
    unproven lead beside the lineage result, and the band can never be above the Court's. A Court that did not run counts as LOW."""
    band, confidence = court.get("band") or "LOW", float(court.get("confidence") or 0)
    missing = [*diagnosis.missing_evidence, *(m for m in court.get("missing_evidence") or [] if m not in diagnosis.missing_evidence)]
    if court.get("verdict") == NOT_RUN:
        return diagnosis.model_copy(update=dict(root_cause_summary=f"Not tested: the deciding checks did not run. {diagnosis.root_cause_summary}",
                                                confidence_score=min(diagnosis.confidence_score, confidence), confidence_band=ConfidenceBand.LOW, missing_evidence=missing))
    if court.get("verdict") == "FALSE_ALARM":
        return diagnosis.model_copy(update=dict(root_cause_summary=f"No active incident. {court.get('why') or ''}".strip(), causal_chain=[],
                                                confidence_score=confidence, confidence_band=ConfidenceBand(band)))
    if court.get("outcome") in _DOUBTS and court.get("root") and court.get("verdict") in ("ROOT_CAUSE", "LIKELY_CAUSE"):  # report 9: a fault the Court found
        return diagnosis.model_copy(update=dict(root_cause_summary=f"Lead, not proven: {court.get('why') or court.get('root')}".strip(), missing_evidence=missing,
                                                confidence_score=min(diagnosis.confidence_score, confidence), confidence_band=ConfidenceBand(band)))
    if court.get("verdict") == "INSUFFICIENT_EVIDENCE" and court.get("outcome") in _DOUBTS:  # report 9: the first line says why it can't tell, never "no active incident"
        return diagnosis.model_copy(update=dict(root_cause_summary=f"Not settled. {court.get('why') or ''}".strip(), causal_chain=[], missing_evidence=missing,
                                                confidence_score=min(diagnosis.confidence_score, confidence), confidence_band=ConfidenceBand.LOW))
    if court.get("verdict") == "INSUFFICIENT_EVIDENCE" and not court.get("root") and diagnosis.root_cause_summary.startswith("No active incident"):  # review X3: the
        return diagnosis.model_copy(update=dict(root_cause_summary=f"Not settled. {court.get('why') or 'No test found a fault, and none was ruled out.'}".strip(),  # headline
                                                causal_chain=[], missing_evidence=missing, confidence_band=ConfidenceBand.LOW))  # never says "no incident" on a verdict that can't tell
    if false_alarm and band == "LOW" and not court.get("root"):
        return diagnosis
    changes, lead = dict(missing_evidence=missing), court.get("lead")
    if court.get("root") and band in ("MEDIUM", "HIGH") and court.get("verdict") in ("ROOT_CAUSE", "LIKELY_CAUSE"):
        changes.update(root_cause_summary=f"Court: {court.get('entry_point') or (describe_lead(lead) if lead else court.get('why') or court.get('root'))}{_needed_as_well(court)}",
                       confidence_score=confidence, confidence_band=ConfidenceBand(band))
    elif _ORDER[diagnosis.confidence_band.value] > _ORDER[band]:
        changes.update(confidence_band=ConfidenceBand(band), confidence_score=min(diagnosis.confidence_score, confidence))
    if court.get("entry_point"):
        changes.setdefault("root_cause_summary", f"Not settled. {court['entry_point']}.")
    if lead:
        changes.setdefault("root_cause_summary", f"Leading suspect (not proven): {describe_lead(lead)}. {diagnosis.root_cause_summary}")
        changes["causal_chain"] = [f"{lead['kind']}:{lead['id']}", *diagnosis.causal_chain]
    return diagnosis.model_copy(update=changes)


def merge_observation(seen: ObserveResult, court: dict) -> ObserveResult:
    """What the evidence says about size, group and first failure replaces what the alert claimed about itself."""
    if court.get("verdict") == NOT_RUN:
        return seen
    if court.get("outcome") in _DOUBTS and court.get("verdict") != "FALSE_ALARM" and not court.get("root"):  # report 10: one story everywhere: not settled is no false alarm
        return seen.model_copy(update=dict(is_false_alarm=False, severity=seen.severity if seen.severity != "INFO" else "LOW",
                                           rationale=f"Impact not known: {court.get('why') or seen.rationale}"))
    if court.get("verdict") == "FALSE_ALARM" or (seen.is_false_alarm and not court.get("root")):
        return seen.model_copy(update=dict(is_false_alarm=True, severity="INFO", rationale=str(court.get("why") or seen.rationale)))
    measured = court.get("severity") or {}
    level = max(seen.severity, _SEVERITY.get(measured.get("level"), "INFO"), key=_SEVERITY_ORDER.index)
    group = next((g for g in court.get("alert_groups") or [] if seen.grouped_alert_ids[0] in g), seen.grouped_alert_ids)
    # Preserve the initial routing decision in the trace and explain any revision.
    book = BOOKS.for_domain(court.get("domain"))
    settled = court.get("root") and court.get("band") in ("HIGH", "MEDIUM") and court.get("verdict") in ("ROOT_CAUSE", "LIKELY_CAUSE")
    final = book.file.removesuffix(".yaml") if book and settled else seen.failure_class
    revision = f" Revised to {final} after testing {court['root']}." if final != seen.failure_class else ""
    return seen.model_copy(update=dict(is_false_alarm=False, failure_class=final, severity=level, grouped_alert_ids=group, first_affected_component=court.get("first_affected") or seen.first_affected_component,
                                       rationale=f"{seen.rationale}{revision} Measured: {measured.get('reason', 'not sized')}."))


def chain_steps(steps: list[TraceStep]) -> None:
    """Hash-chain the trace: each step carries the hash of the one before, so an edited trace no longer verifies."""
    prev = "0" * 64
    for step in steps:
        step.prev_hash = prev
        step.step_hash = prev = step_digest(step, prev)
