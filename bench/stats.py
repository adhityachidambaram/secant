"""Small-sample statistics for before-and-after comparisons. Exact where an exact test exists."""
from __future__ import annotations

import random
from collections import defaultdict
from collections.abc import Callable, Sequence
from math import comb, sqrt


def wilson(hits: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% interval for a share. Stays inside 0 and 1 and is honest about small n (Wilson, 1927)."""
    if n == 0:
        return 0.0, 1.0
    p, d = hits / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, mid - half), min(1.0, mid + half)


def mcnemar(only_first: int, only_second: int) -> float:
    """Exact two-sided p-value for two methods scored on the same incidents: only the incidents where they differ count."""
    n, k = only_first + only_second, min(only_first, only_second)
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def cluster_bootstrap(rows: Sequence[dict], family: Callable[[dict], str], measure: Callable[[Sequence[dict]], float], rounds: int = 2000, seed: int = 0) -> tuple[float, float]:
    """95% interval that resamples whole families: incidents from one generator are alike, so they are not independent evidence."""
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        groups[family(r)].append(r)
    names, rng = sorted(groups), random.Random(seed)
    found = sorted(measure([r for n in rng.choices(names, k=len(names)) for r in groups[n]]) for _ in range(rounds))
    return found[int(0.025 * rounds)], found[int(0.975 * rounds) - 1]


def brier(pairs: Sequence[tuple[float, bool]]) -> float:
    """Mean squared distance between the stated chance and what happened. 0 is perfect, 0.25 is a coin called 50%."""
    return sum((p - hit) ** 2 for p, hit in pairs) / len(pairs)


def calibration_error(pairs: Sequence[tuple[float, bool]], bins: int = 10) -> float:
    """Average gap between stated chance and hit rate, over equal-width bins weighted by size."""
    cells: dict[int, list[tuple[float, bool]]] = defaultdict(list)
    for p, hit in pairs:
        cells[min(int(p * bins), bins - 1)].append((p, hit))
    return sum(len(c) * abs(sum(p for p, _ in c) / len(c) - sum(h for _, h in c) / len(c)) for c in cells.values()) / len(pairs)


def stated_against_true(pairs: Sequence[tuple[float, bool]]) -> dict:
    """How far a stated chance can be trusted: what was said, what was true, and the two usual scores."""
    n = len(pairs)
    return dict(n=n, right=round(sum(hit for _, hit in pairs) / n, 3), stated=round(sum(p for p, _ in pairs) / n, 3), brier=round(brier(pairs), 4), calibration_error=round(calibration_error(pairs), 4))
