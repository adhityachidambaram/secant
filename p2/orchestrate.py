from __future__ import annotations

from itertools import combinations
from pathlib import Path

from p2.attribution import compute_shapley_shares
from p2.counterfactual import run_counterfactual_replay
from p2.reconcile import reconcile_orders_vs_payments
from p2.snapshot import open_readonly_snapshot
from p2.verdicts import determine_outcome
from schemas.p2 import AttributionReport, CounterfactualResult, InterventionType


DEFAULT_CANDIDATES: list[InterventionType] = [
    "use_reference_fx",
    "keep_unmatched_orders",
    "previous_query_version",
]


def run_p2_investigation(
    snapshot_path: str | Path,
    day: str,
    tolerance: int = 0,
    candidates: list[InterventionType] | None = None,
) -> AttributionReport:
    """Run the end-to-end deterministic P2 counterfactual attribution pipeline on a frozen DuckDB snapshot."""
    active_candidates = list(candidates or DEFAULT_CANDIDATES)[:5]
    conn, snap_hash = open_readonly_snapshot(snapshot_path)
    try:
        rec = reconcile_orders_vs_payments(conn, day=day, tolerance=tolerance)
        baseline = run_counterfactual_replay(
            conn,
            day=day,
            interventions=(),
            expected_total=rec.expected_total,
            observed_total=rec.observed_total,
            tolerance=tolerance,
        )

        if rec.is_within_tolerance:
            return AttributionReport(
                snapshot_hash=snap_hash,
                reconciliation=rec,
                fidelity_passed=baseline.fidelity_passed,
                baseline_replayed_total=baseline.replayed_total,
                replays=[baseline],
                shares=[],
                residual=float(rec.gap),
                explained_fraction=1.0,
                outcome="NO_CORRUPTION_FOUND",
                advisory_notes=["Reconciliation within tolerance; no silent data corruption found."],
            )

        replays: list[CounterfactualResult] = [baseline]
        subset_recoveries: dict[frozenset[InterventionType], int] = {frozenset(): 0}

        for r in range(1, len(active_candidates) + 1):
            for combo in combinations(active_candidates, r):
                res = run_counterfactual_replay(
                    conn,
                    day=day,
                    interventions=combo,
                    expected_total=rec.expected_total,
                    observed_total=rec.observed_total,
                    tolerance=tolerance,
                )
                replays.append(res)
                subset_recoveries[frozenset(combo)] = res.recovered_amount

        shares, residual = compute_shapley_shares(
            candidates=active_candidates,
            subset_recoveries=subset_recoveries,
            total_gap=rec.gap,
            tolerance=tolerance,
        )
        outcome = determine_outcome(
            fidelity_passed=baseline.fidelity_passed,
            gap=rec.gap,
            residual=residual,
            tolerance=tolerance,
            shares=shares,
        )
        explained_fraction = (
            round(1.0 - (residual / rec.gap), 4) if rec.gap != 0 else 1.0
        )
        notes: list[str] = []
        if rec.unmatched_payments_total > 0:
            notes.append(
                f"Unexplained residual of {residual:.0f} includes {rec.unmatched_payments_total} "
                "in settled payments with no matching order row; request ingestion logs."
            )

        return AttributionReport(
            snapshot_hash=snap_hash,
            reconciliation=rec,
            fidelity_passed=baseline.fidelity_passed,
            baseline_replayed_total=baseline.replayed_total,
            replays=replays,
            shares=shares,
            residual=residual,
            explained_fraction=explained_fraction,
            outcome=outcome,
            advisory_notes=notes,
        )
    finally:
        conn.close()
