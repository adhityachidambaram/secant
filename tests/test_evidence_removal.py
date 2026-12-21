from datetime import datetime, timezone

from agent.graph import run_secant
from schemas.incident_bundle import AlertSignal, IncidentBundle


def test_evidence_removal_drops_confidence_and_reports_undetermined():
    bundle = IncidentBundle(
        bundle_id="no_evidence_test",
        signal=AlertSignal(
            signal_id="sig-empty",
            timestamp=datetime.now(timezone.utc),
            source_system="airflow",
            component="mart_orders",
            severity="CRITICAL",
            title="Schema column_not_found in mart_orders",
            description="Downstream mart_orders failed",
        ),
        fixtures={},
    )
    package, _, _ = run_secant(bundle)
    assert package.diagnosis.confidence_score <= 0.45
    assert package.diagnosis.confidence_band.value == "LOW"
    assert "Undetermined" in package.diagnosis.root_cause_summary
