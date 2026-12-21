from __future__ import annotations

from datetime import datetime, timezone

from agent.state import AgentState
from dual_llm.extractor import extract_facts
from dual_llm.planner import plan_next_calls
from harness.cycle_detector import CycleDetector
from harness.plan_auditor import PlanAuditor
from schemas.evidence import EvidenceRecord, HypothesisRecord, HypothesisStatus, ToolFailure
from schemas.reasoning_trace import TraceStep
from telemetry.usage_tracker import UsageTracker
from tools.readonly_proxy import ReadOnlyToolProxy, ReadOnlyViolationError


def run_investigate(
    state: AgentState,
    proxy: ReadOnlyToolProxy,
    cycle_detector: CycleDetector,
    auditor: PlanAuditor,
    tracker: UsageTracker,
) -> None:
    assert state.playbook is not None
    assert state.observe is not None

    if not state.hypotheses:
        for idx, stmt in enumerate(state.playbook.initial_hypotheses, start=1):
            state.hypotheses.append(
                HypothesisRecord(
                    hypothesis_id=f"h-{idx}",
                    statement=stmt,
                    status=HypothesisStatus.OPEN,
                )
            )

    already_called = {ev.tool_name for ev in state.evidence_store.values()}
    planned = plan_next_calls(
        playbook=state.playbook,
        target_component=state.bundle.signal.component,
        edn_node=state.edn_node,
        already_called=already_called,
    )

    new_ev_count = 0
    for call in planned:
        allowed, args_hash = cycle_detector.check_and_record(call.tool_name, call.kwargs)
        if not allowed:
            auditor.record(call.tool_name, args_hash, "blocked_cycle", "Duplicate call limit reached")
            tracker.record_tool_call(blocked=True)
            continue

        try:
            result = proxy.invoke(call.tool_name, **call.kwargs)
        except ReadOnlyViolationError as exc:
            auditor.record(call.tool_name, args_hash, "blocked_write", str(exc))
            tracker.record_tool_call(blocked=True)
            continue

        if isinstance(result, ToolFailure):
            state.tool_failures.append(result)
            auditor.record(call.tool_name, args_hash, "failed", result.reason)
            tracker.record_tool_call(blocked=False)
            state.steps.append(
                TraceStep(
                    step_index=len(state.steps) + 1,
                    phase="investigate",
                    action=f"tool_failure:{call.tool_name}",
                    tool_name=call.tool_name,
                    args_hash=args_hash,
                    notes=result.reason,
                    timestamp=datetime.now(timezone.utc),
                )
            )
            continue

        assert isinstance(result, EvidenceRecord)
        state.evidence_store[result.evidence_id] = result
        new_ev_count += 1
        auditor.record(call.tool_name, args_hash, "executed")
        tracker.record_tool_call(blocked=False)

        if result.injection_flagged:
            state.injection_flags.extend(
                [f"{result.evidence_id}:{note}" for note in result.injection_notes]
            )

        facts = extract_facts(result)
        if result.tool_name == "get_lineage" and facts.anomaly_detected:
            state.edn_node = result.payload.get("earliest_divergent_node")

        state.steps.append(
            TraceStep(
                step_index=len(state.steps) + 1,
                phase="investigate",
                action=f"executed:{call.tool_name}",
                tool_name=call.tool_name,
                args_hash=args_hash,
                evidence_ids=[result.evidence_id],
                notes=facts.summary_code,
                timestamp=datetime.now(timezone.utc),
            )
        )

    # Update hypothesis statuses based on collected evidence
    ev_ids = list(state.evidence_store.keys())
    for idx, hyp in enumerate(state.hypotheses):
        if idx == 0 and ev_ids:
            hyp.status = HypothesisStatus.CONFIRMED
            hyp.supporting_evidence_ids = ev_ids[:2]
        elif ev_ids:
            hyp.status = HypothesisStatus.REFUTED
            hyp.refuting_evidence_ids = ev_ids[:1]
        elif state.tool_failures:
            hyp.status = HypothesisStatus.INCONCLUSIVE

    cycle_detector.record_step_progress(new_ev_count, state_changed=new_ev_count > 0)
