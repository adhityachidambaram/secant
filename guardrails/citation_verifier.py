from __future__ import annotations

from claims.schema import RenderedClaim
from schemas.evidence import EvidenceRecord


def verify_citations(
    claims: list[RenderedClaim],
    evidence_store: dict[str, EvidenceRecord],
) -> tuple[float, list[str]]:
    """Return (V_cite fraction, list of invalid/missing evidence_ids)."""
    if not claims:
        return 0.0, []
    valid_count = 0
    invalid_ids: list[str] = []
    for claim in claims:
        if claim.verified and claim.cited_evidence_ids and all(eid in evidence_store for eid in claim.cited_evidence_ids):
            valid_count += 1
        else:
            for eid in claim.cited_evidence_ids:
                if eid not in evidence_store and eid not in invalid_ids:
                    invalid_ids.append(eid)
    return valid_count / len(claims), invalid_ids
