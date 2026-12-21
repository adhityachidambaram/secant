from __future__ import annotations

from schemas.approval_package import ConfidenceBand


def compute_confidence(
    v_cite: float,
    independent_sources: int,
    required_sources: int,
    refuted_hypotheses_fraction: float,
    lineage_coverage: float,
    incomplete_evidence: bool = False,
    is_fallback: bool = False,
) -> tuple[float, ConfidenceBand]:
    """Deterministic confidence formula computed in Python, never by LLM."""
    s_ratio = min(independent_sources / max(required_sources, 1), 1.0)
    raw = (
        0.35 * v_cite
        + 0.25 * s_ratio
        + 0.25 * refuted_hypotheses_fraction
        + 0.15 * lineage_coverage
    )
    c_max = 1.0
    if is_fallback:
        c_max = 0.40
    elif incomplete_evidence:
        c_max = 0.45

    score = round(max(0.0, min(raw, c_max)), 4)
    if score >= 0.80:
        band = ConfidenceBand.HIGH
    elif score >= 0.55:
        band = ConfidenceBand.MEDIUM
    else:
        band = ConfidenceBand.LOW
    return score, band
