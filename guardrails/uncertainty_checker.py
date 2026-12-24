from __future__ import annotations

from harness.budgets import load_budgets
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
    limits = load_budgets()["confidence"]
    c_max = 1.0
    if is_fallback:
        c_max = limits["fallback_playbook_cap"]
    elif incomplete_evidence:
        c_max = limits["incomplete_evidence_cap"]

    score = round(max(0.0, min(raw, c_max)), 4)
    if score >= limits["bands"]["high_min"]:
        band = ConfidenceBand.HIGH
    elif score >= limits["bands"]["medium_min"]:
        band = ConfidenceBand.MEDIUM
    else:
        band = ConfidenceBand.LOW
    return score, band
