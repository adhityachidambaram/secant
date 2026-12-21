from harness.closure_gate import check_evidence_closure
from schemas.evidence import HypothesisRecord, HypothesisStatus


def test_closure_gate_blocks_open_hypotheses_and_uninspected_nodes():
    hyps = [
        HypothesisRecord(hypothesis_id="h-1", statement="Schema drift", status=HypothesisStatus.CONFIRMED),
        HypothesisRecord(hypothesis_id="h-2", statement="Network timeout", status=HypothesisStatus.OPEN),
    ]
    res = check_evidence_closure(
        hypotheses=hyps,
        unverified_claim_count=0,
        uninspected_upstream_nodes=["upstream_raw"],
        tool_failures=[],
        loopback_count=0,
    )
    assert res.passed is False
    assert res.needs_loopback is True
    assert len(res.reasons) == 2

    hyps[1].status = HypothesisStatus.REFUTED
    res_ok = check_evidence_closure(
        hypotheses=hyps,
        unverified_claim_count=0,
        uninspected_upstream_nodes=[],
        tool_failures=[],
        loopback_count=0,
    )
    assert res_ok.passed is True
