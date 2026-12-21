from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import tempfile

from agent.graph import run_secant
from schemas.incident_bundle import AlertSignal, IncidentBundle, LineageEdge, LineageNode


def run_live_sqlite_demo() -> None:
    """Create a temporary SQLite DB with a broken pipeline, then investigate it strictly read-only."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "pipeline.db"
        conn = sqlite3.connect(db_path)
        conn.execute("CREATE TABLE raw_orders (id INTEGER, amount_cents INTEGER)")
        conn.execute("INSERT INTO raw_orders VALUES (1, 1000), (2, NULL)")
        conn.execute("CREATE TABLE pipeline_runs (task TEXT, status TEXT, error_msg TEXT)")
        conn.execute("INSERT INTO pipeline_runs VALUES ('mart_revenue', 'FAILED', 'NULL amount_cents in raw_orders')")
        conn.commit()
        conn.close()

        # Open strictly read-only via SQLite URI
        ro_conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        runs = ro_conn.execute("SELECT task, status, error_msg FROM pipeline_runs").fetchall()
        rows = ro_conn.execute("SELECT id, amount_cents FROM raw_orders").fetchall()
        ro_conn.close()

        bundle = IncidentBundle(
            bundle_id="live_sqlite_demo",
            signal=AlertSignal(
                signal_id="sig-live-1",
                timestamp=datetime.now(timezone.utc),
                source_system="sqlite_pipeline",
                component="mart_revenue",
                severity="CRITICAL",
                title="Pipeline task failed: mart_revenue",
                description=runs[0][2],
            ),
            lineage_nodes=[
                LineageNode(node_id="raw_orders", node_type="sqlite_table", status="DEGRADED"),
                LineageNode(node_id="mart_revenue", node_type="sqlite_table", status="FAILED"),
            ],
            lineage_edges=[LineageEdge(upstream_id="raw_orders", downstream_id="mart_revenue")],
            fixtures={
                "logs": [{"component": "raw_orders", "level": "ERROR", "msg": runs[0][2]}],
                "source_data": {"raw_orders": [{"id": r[0], "amount_cents": r[1]} for r in rows]},
            },
        )
        package, _, _ = run_secant(bundle)
        print(f"[LIVE DEMO] gate={package.gate_status.value} edn={package.diagnosis.earliest_divergent_node} conf={package.diagnosis.confidence_score}")


if __name__ == "__main__":
    run_live_sqlite_demo()
