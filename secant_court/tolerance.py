"""How far the report may be off the independent number before it counts as wrong. The same rule raises the alert and judges the repair."""
from __future__ import annotations

import statistics
from collections.abc import Sequence

UNMEASURED, SMALLEST = 0.005, 0.0005  # shares of the total: before healthy days have shown anything, and for a report that always agrees
ENOUGH_DAYS, USUAL_GAPS = 7, 4


def usual_gap(apart: Sequence[float]) -> float:
    """How far report and ledger usually are apart (root mean square of the shares), leaving out days that were wrong themselves."""
    if not apart:
        return 0.0
    rough = 1.4826 * statistics.median(abs(g) for g in apart)
    sound = [g for g in apart if abs(g) <= max(USUAL_GAPS * rough, SMALLEST)]
    return (sum(g * g for g in sound) / len(sound)) ** 0.5


def tolerance(contract: dict, expected: float | None, days: int, usual: float) -> float:
    """As a share of the total: what the metric's owner states, or a few times what healthy days showed. Where the two always agreed to the
    cent, a difference of a tenth of a percent is a fault, not noise."""
    stated = contract.get("tolerance")
    if isinstance(stated, (int, float)) and expected:
        return abs(stated / expected)
    return max(SMALLEST if days >= ENOUGH_DAYS else UNMEASURED, USUAL_GAPS * usual)
