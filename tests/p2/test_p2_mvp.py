from __future__ import annotations

from pathlib import Path

import duckdb

from p2.orchestrate import run_p2_investigation


def _build_worked_example_db(db_path: Path, healthy: bool = False) -> None:
    if db_path.exists():
        db_path.unlink()
    conn = duckdb.connect(str(db_path))
    conn.execute("CREATE TABLE customers (customer_id INT, region VARCHAR);")
    conn.execute(
        "CREATE TABLE orders (order_id INT, customer_id INT, order_day VARCHAR, currency VARCHAR, amount INT, status VARCHAR);"
    )
    conn.execute("CREATE TABLE fx_used (ccy VARCHAR, day VARCHAR, rate INT);")
    conn.execute("CREATE TABLE fx_reference (ccy VARCHAR, day VARCHAR, rate INT);")
    conn.execute("CREATE TABLE payments (payment_id INT, order_id INT, payment_day VARCHAR, amount_inr INT, status VARCHAR);")

    conn.execute("INSERT INTO customers VALUES (1, 'IN'), (2, 'US');")
    if healthy:
        # Healthy sales spike: ₹5,00,000 in both orders and payments
        conn.execute("INSERT INTO orders VALUES (101, 1, '2026-12-20', 'INR', 500000, 'PAID');")
        conn.execute("INSERT INTO payments VALUES (1, 101, '2026-12-20', 500000, 'SETTLED');")
        conn.execute("INSERT INTO fx_used VALUES ('USD', '2026-12-20', 85);")
        conn.execute("INSERT INTO fx_reference VALUES ('USD', '2026-12-20', 85);")
    else:
        # Worked example from Section 4.5:
        # - ₹3,92,000 correctly counted INR orders
        # - $1,200 USD orders converted at 80 instead of 85 (₹6,000 short)
        # - JOIN to customers drops one $20 USD order (customer_id=999) and ₹2,300 INR order
        #   (at rate 80: 20*80 + 2300 = ₹3,900; at rate 85: 20*85 + 2300 = ₹4,000)
        # - ₹2,000 of ledger payments have no order row at all (order_id=9999)
        conn.execute("INSERT INTO orders VALUES (101, 1, '2026-12-20', 'INR', 392000, 'PAID');")
        conn.execute("INSERT INTO orders VALUES (102, 2, '2026-12-20', 'USD', 1200, 'PAID');")
        conn.execute("INSERT INTO orders VALUES (103, 999, '2026-12-20', 'USD', 20, 'PAID');")
        conn.execute("INSERT INTO orders VALUES (104, 999, '2026-12-20', 'INR', 2300, 'PAID');")
        conn.execute("INSERT INTO fx_used VALUES ('USD', '2026-12-20', 80);")
        conn.execute("INSERT INTO fx_reference VALUES ('USD', '2026-12-20', 85);")
        conn.execute("INSERT INTO payments VALUES (1, 101, '2026-12-20', 498000, 'SETTLED');")
        conn.execute("INSERT INTO payments VALUES (2, 9999, '2026-12-20', 2000, 'SETTLED');")

    conn.close()


def test_p2_worked_example_partial(tmp_path: Path) -> None:
    db_path = tmp_path / "worked_example.duckdb"
    _build_worked_example_db(db_path, healthy=False)

    report = run_p2_investigation(db_path, day="2026-12-20", tolerance=0)
    assert report.fidelity_passed is True
    assert report.reconciliation.expected_total == 500000
    assert report.reconciliation.observed_total == 488000
    assert report.reconciliation.gap == 12000
    assert report.outcome == "PARTIAL"
    assert report.residual == 2000.0

    shares = {s.intervention: s for s in report.shares}
    assert shares["use_reference_fx"].share_amount == 6050.0
    assert shares["use_reference_fx"].status == "CONFIRMED"
    assert shares["keep_unmatched_orders"].share_amount == 3950.0
    assert shares["keep_unmatched_orders"].status == "CONFIRMED"
    assert shares["previous_query_version"].share_amount == 0.0
    assert shares["previous_query_version"].status == "REFUTED"


def test_p2_healthy_sales_spike_no_corruption(tmp_path: Path) -> None:
    db_path = tmp_path / "healthy_spike.duckdb"
    _build_worked_example_db(db_path, healthy=True)

    report = run_p2_investigation(db_path, day="2026-12-20", tolerance=0)
    assert report.fidelity_passed is True
    assert report.reconciliation.gap == 0
    assert report.outcome == "NO_CORRUPTION_FOUND"
