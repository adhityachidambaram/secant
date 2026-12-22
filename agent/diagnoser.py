from __future__ import annotations

from agent.state import AgentState
from claims import ClaimFrame, render_claims
from guardrails.citation_verifier import verify_citations
from guardrails.uncertainty_checker import compute_confidence
from schemas.approval_package import DiagnosisResult
from schemas.evidence import HypothesisStatus


def run_diagnose(state: AgentState) -> DiagnosisResult:
    assert state.observe is not None
    assert state.playbook is not None

    frames: list[ClaimFrame] = []
    for idx, (ev_id, ev) in enumerate(state.evidence_store.items(), start=1):
        if ev.tool_name == "get_lineage":
            frames.append(
                ClaimFrame(
                    claim_id=f"c-{idx}",
                    claim_type="entity_state",
                    subject_evidence_id=ev_id,
                    subject_path="earliest_divergent_node",
                    relation="isolated_as_edn",
                    summary_template="Earliest divergent node {relation}: {subject}",
                )
            )
        elif ev.tool_name == "get_logs" and ev.payload.get("entries"):
            frames.append(
                ClaimFrame(
                    claim_id=f"c-{idx}",
                    claim_type="entity_state",
                    subject_evidence_id=ev_id,
                    subject_path="entries.0.msg",
                    relation="logged_error",
                    summary_template="Log entry {relation}: {subject}",
                )
            )

    verified, unverified = render_claims(frames, state.evidence_store)
    state.verified_claims = verified
    state.unverified_claims = unverified

    v_cite, _ = verify_citations(verified + unverified, state.evidence_store)
    independent_sources = len({ev.source for ev in state.evidence_store.values()})
    refuted_count = sum(1 for h in state.hypotheses if h.status == HypothesisStatus.REFUTED)
    r_hyp = refuted_count / max(len(state.hypotheses), 1)
    l_cov = 1.0 if any(ev.tool_name == "get_lineage" for ev in state.evidence_store.values()) else 0.0

    confirmed_count = sum(1 for h in state.hypotheses if h.status == HypothesisStatus.CONFIRMED)
    missing_evidence = [f"{tf.tool_name}: {tf.reason}" for tf in state.tool_failures]
    incomplete = (
        bool(state.tool_failures)
        or independent_sources < state.playbook.min_independent_sources
        or (not state.observe.is_false_alarm and confirmed_count == 0)
    )

    score, band = compute_confidence(
        v_cite=v_cite if frames else (1.0 if state.observe.is_false_alarm else 0.0),
        independent_sources=independent_sources,
        required_sources=state.playbook.min_independent_sources,
        refuted_hypotheses_fraction=r_hyp,
        lineage_coverage=l_cov,
        incomplete_evidence=incomplete,
        is_fallback=state.playbook.is_fallback,
    )

    if state.observe.is_false_alarm:
        root_cause = "No active incident; transient signal self-recovered."
    elif confirmed_count == 0 and not state.edn_node:
        root_cause = "Undetermined: insufficient confirming evidence."
    elif state.edn_node:
        root_cause = f"Root cause isolated at upstream node '{state.edn_node}' under {state.playbook.name}."
    else:
        root_cause = f"Confirmed under {state.playbook.name}; see verified claims and evidence."

    return DiagnosisResult(
        symptom_summary=state.bundle.signal.description,
        root_cause_summary=root_cause,
        earliest_divergent_node=state.edn_node,
        causal_chain=[state.edn_node, state.bundle.signal.component] if state.edn_node else [state.bundle.signal.component],
        verified_claims=[c.model_dump() for c in verified],
        unverified_claims=[c.model_dump() for c in unverified],
        hypotheses=state.hypotheses,
        confidence_score=score,
        confidence_band=band,
        missing_evidence=missing_evidence,
        tool_failures=state.tool_failures,
    )
