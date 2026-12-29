from datetime import datetime, timezone

from claims import ClaimFrame, render_claims
from guardrails.citation_verifier import verify_citations
from schemas.evidence import EvidenceRecord


def test_proof_carrying_claims_inject_verbatim_and_fail_closed():
    ev_store = {
        "ev-001": EvidenceRecord(
            evidence_id="ev-001",
            source="get_metrics",
            tool_name="get_metrics",
            collected_at=datetime.now(timezone.utc),
            payload={"metrics": {"row_count": 0}},
        ),
        "ev-002": EvidenceRecord(
            evidence_id="ev-002",
            source="get_metrics",
            tool_name="get_metrics",
            collected_at=datetime.now(timezone.utc),
            payload={"metrics": {"row_count": 1200}},
        ),
    }

    frames = [
        ClaimFrame(
            claim_id="c-1",
            claim_type="metric_delta",
            subject_evidence_id="ev-001",
            subject_path="metrics.row_count",
            relation="changed",
            object_evidence_id="ev-002",
            object_path="metrics.row_count",
            summary_template="Current row_count {subject} {relation} baseline {object}",
        ),
        ClaimFrame(
            claim_id="c-2",
            claim_type="entity_state",
            subject_evidence_id="ev-999",
            subject_path="status",
            relation="is",
        ),
    ]

    verified, unverified = render_claims(frames, ev_store)
    assert len(verified) == 1
    assert "decreased_vs (0 < 1200)" in verified[0].rendered_text
    assert len(unverified) == 1
    assert unverified[0].status == "UNVERIFIED"

    v_cite, invalid = verify_citations(verified + unverified, ev_store)
    assert v_cite == 0.5
    assert invalid == []
