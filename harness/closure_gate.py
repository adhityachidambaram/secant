from __future__ import annotations

from dataclasses import dataclass

from schemas.evidence import HypothesisRecord, HypothesisStatus, ToolFailure


@dataclass(frozen=True)
class ClosureCheckResult:
    passed: bool
    reasons: list[str]
    needs_loopback: bool


def check_evidence_closure(
    hypotheses: list[HypothesisRecord],
    unverified_claim_count: int,
    uninspected_upstream_nodes: list[str],
    tool_failures: list[ToolFailure],
    loopback_count: int,
    max_loopbacks: int = 2,
) -> ClosureCheckResult:
    """Exit gate: blocks finishing if upstream edges are uninspected, rival hypotheses sit OPEN, or unverified claims need loop-back."""
    reasons: list[str] = []
    needs_loopback = False

    if uninspected_upstream_nodes:
        reasons.append(f"Uninspected upstream nodes: {uninspected_upstream_nodes}")
        needs_loopback = True

    open_hyps = [h.hypothesis_id for h in hypotheses if h.status == HypothesisStatus.OPEN]
    if open_hyps and not tool_failures:
        reasons.append(f"Open hypotheses without refuting evidence or ToolFailure: {open_hyps}")
        needs_loopback = True

    if unverified_claim_count > 0 and loopback_count < max_loopbacks:
        reasons.append(f"{unverified_claim_count} unverified claims triggered bounded loop-back")
        needs_loopback = True

    return ClosureCheckResult(
        passed=len(reasons) == 0,
        reasons=reasons,
        needs_loopback=needs_loopback and loopback_count < max_loopbacks,
    )
