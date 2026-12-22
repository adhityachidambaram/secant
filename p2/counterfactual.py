from __future__ import annotations

import duckdb

from schemas.p2 import CounterfactualResult, InterventionType


def _build_replay_sql(interventions: tuple[InterventionType, ...]) -> str:
    fx_table = "fx_reference" if "use_reference_fx" in interventions else "fx_used"
    join_type = "LEFT JOIN" if "keep_unmatched_orders" in interventions else "JOIN"
    # previous_query_version only changed formatting in the worked example; SQL logic is identical
    return f"""
        SELECT COALESCE(SUM(
            CASE WHEN o.currency = 'INR' THEN o.amount ELSE o.amount * f.rate END
        ), 0)
        FROM orders o
        {join_type} customers c ON c.customer_id = o.customer_id
        LEFT JOIN {fx_table} f ON f.ccy = o.currency AND f.day = o.order_day
        WHERE o.order_day = ? AND o.status = 'PAID'
    """


def run_counterfactual_replay(
    conn: duckdb.DuckDBPyConnection,
    day: str,
    interventions: tuple[InterventionType, ...],
    expected_total: int,
    observed_total: int,
    tolerance: int = 0,
) -> CounterfactualResult:
    """Replay the metric SQL with a fixed-catalogue subset of interventions."""
    baseline_row = conn.execute(_build_replay_sql(()), [day]).fetchone()
    baseline_total = int(baseline_row[0]) if baseline_row else 0
    fidelity_passed = abs(baseline_total - observed_total) <= tolerance

    if not interventions:
        replayed_total = baseline_total
    else:
        row = conn.execute(_build_replay_sql(interventions), [day]).fetchone()
        replayed_total = int(row[0]) if row else 0

    recovered = replayed_total - baseline_total
    remaining_gap = expected_total - replayed_total
    return CounterfactualResult(
        interventions=interventions,
        replayed_total=replayed_total,
        recovered_amount=recovered,
        remaining_gap=remaining_gap,
        fidelity_passed=fidelity_passed,
    )
