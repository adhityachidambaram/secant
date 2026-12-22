from __future__ import annotations

from schemas.p2 import P2Outcome, ShapleyShare


def determine_outcome(
    fidelity_passed: bool,
    gap: int,
    residual: float,
    tolerance: int,
    shares: list[ShapleyShare],
) -> P2Outcome:
    """Determine honest P2 outcome from fidelity, residual, and confirmed causes."""
    if not fidelity_passed:
        return "INCONCLUSIVE"
    if abs(gap) <= tolerance:
        return "NO_CORRUPTION_FOUND"
    confirmed = [s for s in shares if s.status == "CONFIRMED"]
    if not confirmed:
        return "INCONCLUSIVE"
    if abs(residual) <= tolerance:
        return "VERIFIED"
    return "PARTIAL"
