from __future__ import annotations

from claims.relations import compute_relation, resolve_dot_path
from claims.schema import ClaimFrame, RenderedClaim
from schemas.evidence import EvidenceRecord


def render_claim_frame(
    frame: ClaimFrame,
    evidence_store: dict[str, EvidenceRecord],
) -> RenderedClaim:
    """Inject verbatim values from evidence_store; fail closed as UNVERIFIED on missing IDs/paths."""
    subj_ev = evidence_store.get(frame.subject_evidence_id)
    if subj_ev is None:
        return RenderedClaim(
            claim_id=frame.claim_id,
            claim_type=frame.claim_type,
            verified=False,
            status="UNVERIFIED",
            rendered_text=f"[UNVERIFIED] Missing evidence_id '{frame.subject_evidence_id}'",
            cited_evidence_ids=[],
            failure_reason=f"Missing subject_evidence_id '{frame.subject_evidence_id}'",
        )

    ok_subj, subj_val = resolve_dot_path(subj_ev.payload, frame.subject_path)
    if not ok_subj:
        return RenderedClaim(
            claim_id=frame.claim_id,
            claim_type=frame.claim_type,
            verified=False,
            status="UNVERIFIED",
            rendered_text=f"[UNVERIFIED] Missing path '{frame.subject_path}' in '{frame.subject_evidence_id}'",
            cited_evidence_ids=[frame.subject_evidence_id],
            failure_reason=f"Missing subject_path '{frame.subject_path}'",
        )

    cited = [frame.subject_evidence_id]
    obj_val = ""
    relation_str = frame.relation

    if frame.object_evidence_id is not None and frame.object_path is not None:
        obj_ev = evidence_store.get(frame.object_evidence_id)
        if obj_ev is None:
            return RenderedClaim(
                claim_id=frame.claim_id,
                claim_type=frame.claim_type,
                verified=False,
                status="UNVERIFIED",
                rendered_text=f"[UNVERIFIED] Missing object evidence_id '{frame.object_evidence_id}'",
                cited_evidence_ids=cited,
                failure_reason=f"Missing object_evidence_id '{frame.object_evidence_id}'",
            )
        ok_obj, resolved_obj = resolve_dot_path(obj_ev.payload, frame.object_path)
        if not ok_obj:
            return RenderedClaim(
                claim_id=frame.claim_id,
                claim_type=frame.claim_type,
                verified=False,
                status="UNVERIFIED",
                rendered_text=f"[UNVERIFIED] Missing object path '{frame.object_path}' in '{frame.object_evidence_id}'",
                cited_evidence_ids=cited,
                failure_reason=f"Missing object_path '{frame.object_path}'",
            )
        if frame.object_evidence_id not in cited:
            cited.append(frame.object_evidence_id)
        obj_val = resolved_obj
        relation_str = compute_relation(subj_val, obj_val, frame.relation)

    text = frame.summary_template.format(
        subject=repr(subj_val),
        relation=relation_str,
        object=repr(obj_val) if obj_val != "" else "",
    ).strip()

    return RenderedClaim(
        claim_id=frame.claim_id,
        claim_type=frame.claim_type,
        verified=True,
        status="VERIFIED",
        rendered_text=text,
        cited_evidence_ids=cited,
    )


def render_claims(
    frames: list[ClaimFrame],
    evidence_store: dict[str, EvidenceRecord],
) -> tuple[list[RenderedClaim], list[RenderedClaim]]:
    verified: list[RenderedClaim] = []
    unverified: list[RenderedClaim] = []
    for frame in frames:
        rendered = render_claim_frame(frame, evidence_store)
        if rendered.verified:
            verified.append(rendered)
        else:
            unverified.append(rendered)
    return verified, unverified
