from __future__ import annotations

import duckdb

from schemas.p2 import ReconciliationResult


def reconcile_orders_vs_payments(
    conn: duckdb.DuckDBPyConnection,
    day: str,
    tolerance: int = 0,
) -> ReconciliationResult:
    """Compare independent payment settlement ledger against dashboard revenue."""
    expected_row = conn.execute(
        "SELECT COALESCE(SUM(amount_inr), 0) FROM payments WHERE payment_day = ? AND status = 'SETTLED'",
        [day],
    ).fetchone()
    expected_total = int(expected_row[0]) if expected_row else 0

    observed_row = conn.execute(
        """
        SELECT COALESCE(SUM(
            CASE WHEN o.currency = 'INR' THEN o.amount ELSE o.amount * f.rate END
        ), 0)
        FROM orders o
        JOIN customers c ON c.customer_id = o.customer_id
        LEFT JOIN fx_used f ON f.ccy = o.currency AND f.day = o.order_day
        WHERE o.order_day = ? AND o.status = 'PAID'
        """,
        [day],
    ).fetchone()
    observed_total = int(observed_row[0]) if observed_row else 0

    unmatched_row = conn.execute(
        """
        SELECT COALESCE(SUM(p.amount_inr), 0)
        FROM payments p
        LEFT JOIN orders o ON o.order_id = p.order_id
        WHERE p.payment_day = ? AND p.status = 'SETTLED' AND o.order_id IS NULL
        """,
        [day],
    ).fetchone()
    unmatched_payments_total = int(unmatched_row[0]) if unmatched_row else 0

    gap = expected_total - observed_total
    return ReconciliationResult(
        expected_total=expected_total,
        observed_total=observed_total,
        gap=gap,
        unmatched_payments_total=unmatched_payments_total,
        is_within_tolerance=abs(gap) <= tolerance,
    )
