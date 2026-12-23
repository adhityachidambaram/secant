from __future__ import annotations

import duckdb

from p2.contract import DEFAULT_CONTRACT, load_contract
from schemas.p2 import ReconciliationResult


def _scalar(conn: duckdb.DuckDBPyConnection, sql: str | None, day: str) -> int:
    if not sql:
        return 0
    row = conn.execute(sql, [day]).fetchone()
    return int(row[0]) if row and row[0] is not None else 0


def reconcile_orders_vs_payments(
    conn: duckdb.DuckDBPyConnection,
    day: str,
    tolerance: int = 0,
    contract_path=DEFAULT_CONTRACT,
) -> ReconciliationResult:
    """Compare the independent reference (expected_sql) with the reported metric (observed_sql), both from the contract."""
    contract = load_contract(contract_path)
    expected_total = _scalar(conn, contract["expected_sql"], day)
    observed_total = _scalar(conn, contract["observed_sql"], day)
    unmatched_payments_total = _scalar(conn, contract.get("unmatched_sql"), day)
    gap = expected_total - observed_total
    return ReconciliationResult(
        expected_total=expected_total,
        observed_total=observed_total,
        gap=gap,
        unmatched_payments_total=unmatched_payments_total,
        is_within_tolerance=abs(gap) <= tolerance,
    )
