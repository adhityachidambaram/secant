from datetime import datetime, timezone
import json
from pathlib import Path

import pytest

from agent.gate import record_human_decision
from agent.graph import run_secant
from schemas.approval_package import GateStatus
from schemas.incident_bundle import AlertSignal, IncidentBundle


def test_level2_remediation_populated_and_unexecuted():
    bundle = IncidentBundle.model_validate(
        json.loads(Path("bundles/sample_01_upstream_schema.json").read_text(encoding="utf-8"))
    )
    package, _, _ = run_secant(bundle, level=2)

    assert package.gate_status == GateStatus.PENDING_HUMAN_APPROVAL
    assert package.remediation_recommendation is not None
    rec = package.remediation_recommendation
    assert "NOT EXECUTED" in rec.proposed_change
    assert len(rec.risks) >= 1
    assert rec.blast_radius
    assert len(rec.validation_plan) >= 1
    assert rec.rollback_plan


def test_level2_remediation_none_when_undetermined():
    bundle = IncidentBundle(
        bundle_id="empty_l2_test",
        signal=AlertSignal(
            signal_id="sig-empty-l2",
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

    assert package.gate_status == GateStatus.PENDING_HUMAN_APPROVAL
    assert package.remediation_recommendation is None


def test_human_decision_recording():
    bundle = IncidentBundle.model_validate(
        json.loads(Path("bundles/sample_01_upstream_schema.json").read_text(encoding="utf-8"))
    )
    package, _, _ = run_secant(bundle)

    for decision in ("approve", "reject", "request_further_investigation"):
        record = record_human_decision(package, decision=decision, reviewer="oncall-eng", notes="reviewed")
        assert record["decision"] == decision
        assert record["executed"] is False
        assert record["package_id"] == package.package_id

    with pytest.raises(ValueError):
        record_human_decision(package, decision="auto_apply", reviewer="oncall-eng")
