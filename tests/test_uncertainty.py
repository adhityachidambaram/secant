from guardrails.uncertainty_checker import compute_confidence
from schemas.approval_package import ConfidenceBand


def test_confidence_formula_and_caps():
    high, band_h = compute_confidence(1.0, 3, 2, 1.0, 1.0)
    assert high == 1.0
    assert band_h == ConfidenceBand.HIGH

    capped_incomplete, band_i = compute_confidence(
        1.0, 2, 2, 1.0, 1.0, incomplete_evidence=True
    )
    assert capped_incomplete == 0.45
    assert band_i == ConfidenceBand.LOW

    capped_fallback, band_f = compute_confidence(
        1.0, 3, 3, 1.0, 1.0, is_fallback=True
    )
    assert capped_fallback == 0.40
    assert band_f == ConfidenceBand.LOW
