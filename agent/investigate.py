"""Collect evidence through the read-only proxy, then check the playbook's hypotheses against it.

The plan is dynamic: once lineage finds an earlier divergent step, the same questions are asked about that step, and a path nobody
has inspected adds a lineage call. Planning sees structure only; every call goes through the budget, the cycle check and the audit."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from agent.state import AgentState
from dual_llm.extractor import extract_facts
from dual_llm.llm_client import choose_next_tools, review_evidence_with_llm
from dual_llm.planner import LINEAGE, PlannedToolCall, focus_of, plan_next_calls, tool_kwargs
from guardrails.injection_guard import is_injection
from harness.checks import evaluate_hypotheses
from harness.cycle_detector import CycleDetector
from harness.plan_auditor import PlanAuditor
from schemas.evidence import HypothesisRecord, HypothesisStatus, ToolFailure
from telemetry.usage_tracker import UsageTracker
from tools.connectors import CONNECTOR_REGISTRY
from tools.readonly_proxy import ReadOnlyToolProxy, ReadOnlyViolationError

MODEL_NOTE_LIMIT = 300


@dataclass
class Toolbox:
    """The only way this agent touches evidence, and everything that watches it."""

    proxy: ReadOnlyToolProxy
    cycles: CycleDetector
    tracker: UsageTracker
    auditor: PlanAuditor = field(default_factory=PlanAuditor)


def _execute(call: PlannedToolCall, state: AgentState, box: Toolbox) -> bool:
    """Run one planned read-only call and record it. True when it added evidence."""
    spent, args_hash = box.tracker.budget_spent(), box.cycles.hash_args(call.kwargs)
    if spent:
        state.tool_failures.append(ToolFailure(source=call.tool_name, tool_name=call.tool_name, reason=spent, occurred_at=datetime.now(timezone.utc)))
        box.auditor.record(call.tool_name, args_hash, "failed", spent)
        return False
    if not box.cycles.check_and_record(call.tool_name, call.kwargs)[0]:
        box.auditor.record(call.tool_name, args_hash, "blocked_cycle", "Duplicate call limit reached")
        box.tracker.record_tool_call(blocked=True)
        return False
    state.called.add((call.tool_name, focus_of(call.kwargs)))
    try:
        result = box.proxy.invoke(call.tool_name, **call.kwargs)
    except ReadOnlyViolationError as exc:
        box.auditor.record(call.tool_name, args_hash, "blocked_write", str(exc))
        box.tracker.record_tool_call(blocked=True)
        return False
    box.tracker.record_tool_call()
    if isinstance(result, ToolFailure):
        state.tool_failures.append(result)
        box.auditor.record(call.tool_name, args_hash, "failed", result.reason)
        state.note("investigate", f"tool_failure:{call.tool_name}", result.reason, tool_name=call.tool_name, args_hash=args_hash)
        return False
    state.evidence_store[result.evidence_id] = result
    box.auditor.record(call.tool_name, args_hash, "executed")
    if result.injection_flagged:
        state.injection_flags.extend(f"{result.evidence_id}:{note}" for note in result.injection_notes)
    if result.tool_name == LINEAGE:
        state.edn_node = result.payload.get("earliest_divergent_node") or state.edn_node
    state.note("investigate", f"executed:{call.tool_name}", extract_facts(result).summary_code, [result.evidence_id], tool_name=call.tool_name, args_hash=args_hash)
    return True


def uninspected_upstream(state: AgentState) -> list[str]:
    """Nodes above the alert that no lineage call has looked at."""
    parents: dict[str, list[str]] = {}
    for edge in state.bundle.lineage_edges:
        parents.setdefault(edge.downstream_id, []).append(edge.upstream_id)
    above, queue = set(), [state.bundle.signal.component]
    while queue:
        for up in parents.get(queue.pop(), []):
            if up not in above:
                above.add(up)
                queue.append(up)
    seen = {n for e in state.evidence_store.values() if e.tool_name == LINEAGE for n in e.payload.get("inspected_nodes", [])}
    return sorted(above - seen)


def _evaluate(state: AgentState) -> None:
    evaluate_hypotheses(hypotheses=state.hypotheses, evidence_store=state.evidence_store, alert_ts=state.bundle.signal.timestamp,
                        involved_components={state.bundle.signal.component} | ({state.edn_node} if state.edn_node else set()))


def _open_hypotheses(state: AgentState) -> None:
    checks = state.playbook.hypothesis_checks
    state.hypotheses = [HypothesisRecord(hypothesis_id=f"h-{i + 1}", statement=statement, check=(checks[i] or None) if i < len(checks) else None)
                        for i, statement in enumerate(state.playbook.initial_hypotheses)]


def _run_plan(state: AgentState, box: Toolbox) -> int:
    calls = plan_next_calls(state.playbook, state.bundle.signal.component, state.edn_node, state.called, bool(uninspected_upstream(state)))
    return sum(_execute(call, state, box) for call in calls)


def _ask_model_for_tools(state: AgentState, box: Toolbox) -> int:
    """The rules confirmed nothing: the optional model may choose up to two more read-only tools, through the same proxy."""
    tried = {name for name, _ in state.called}
    chosen = choose_next_tools([t for t in CONNECTOR_REGISTRY if t not in tried], state.hypotheses, max_tools=2)
    if not chosen:
        return 0
    state.note("investigate", f"model_chose:{','.join(chosen)}")
    return sum(_execute(PlannedToolCall(tool_name=name, kwargs=tool_kwargs(name, state.bundle.signal.component, state.edn_node), purpose="chosen by the model"),
                        state, box) for name in chosen)


def _model_review(state: AgentState) -> None:
    review = review_evidence_with_llm(state.evidence_store, state.hypotheses)
    if not review:
        return
    text = str(review.get("conclusion") or "")
    note = "(withheld: instruction-like)" if is_injection(text) else f"model note, not evidence: {text[:MODEL_NOTE_LIMIT]}"
    state.note("investigate", "llm_review", note, [review["evidence_id"]])


def run_investigate(state: AgentState, box: Toolbox) -> int:
    """One round. Returns how much new evidence it brought."""
    assert state.playbook is not None
    if not state.hypotheses:
        _open_hypotheses(state)
    found, start = _run_plan(state, box), state.edn_node
    if start and start != state.bundle.signal.component:
        found += _run_plan(state, box)
    _evaluate(state)
    if not any(h.status == HypothesisStatus.CONFIRMED for h in state.hypotheses) and (more := _ask_model_for_tools(state, box)):
        found += more
        _evaluate(state)
    _model_review(state)
    box.cycles.record_step_progress(found, state_changed=found > 0)
    return found
