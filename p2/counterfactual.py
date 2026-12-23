from __future__ import annotations

import duckdb

from p2.contract import DEFAULT_CONTRACT, apply_interventions, load_contract
from schemas.p2 import CounterfactualResult, InterventionType


def _build_replay_sql(interventions: tuple[InterventionType, ...], contract: dict) -> str:
    """The metric SQL from the contract with the chosen interventions applied; no table names in this file."""
    return apply_interventions(contract["observed_sql"], interventions, contract)


def run_counterfactual_replay(
    conn: duckdb.DuckDBPyConnection,
    day: str,
    interventions: tuple[InterventionType, ...],
    expected_total: int,
    observed_total: int,
    tolerance: int = 0,
    contract_path=DEFAULT_CONTRACT,
) -> CounterfactualResult:
    """Replay the metric SQL with a subset of the contract's interventions on the read-only snapshot."""
    contract = load_contract(contract_path)
    baseline_row = conn.execute(_build_replay_sql((), contract), [day]).fetchone()
    baseline_total = int(baseline_row[0]) if baseline_row else 0
    fidelity_passed = abs(baseline_total - observed_total) <= tolerance

    if not interventions:
        replayed_total = baseline_total
    else:
        row = conn.execute(_build_replay_sql(interventions, contract), [day]).fetchone()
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
