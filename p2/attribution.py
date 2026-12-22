from __future__ import annotations

from itertools import combinations
from math import factorial

from schemas.p2 import InterventionType, ShapleyShare


def compute_shapley_shares(
    candidates: list[InterventionType],
    subset_recoveries: dict[frozenset[InterventionType], int],
    total_gap: int,
    tolerance: int = 0,
) -> tuple[list[ShapleyShare], float]:
    """Compute exact Shapley shares across candidate interventions and the unexplained residual."""
    n = len(candidates)
    shares: list[ShapleyShare] = []

    for c in candidates:
        others = [x for x in candidates if x != c]
        phi = 0.0
        for k in range(len(others) + 1):
            weight = factorial(k) * factorial(n - k - 1) / factorial(n)
            for sub in combinations(others, k):
                s = frozenset(sub)
                v_with = subset_recoveries.get(s | {c}, 0)
                v_without = subset_recoveries.get(s, 0)
                phi += weight * (v_with - v_without)

        status = "CONFIRMED" if abs(phi) > tolerance else "REFUTED"
        shares.append(
            ShapleyShare(
                intervention=c,
                share_amount=round(phi, 2),
                status=status,
            )
        )

    full_recovery = subset_recoveries.get(frozenset(candidates), 0)
    residual = float(total_gap - full_recovery)
    return shares, residual
