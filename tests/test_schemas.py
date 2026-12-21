from datetime import datetime, timezone
import yaml
from pathlib import Path

from schemas import (
    AlertSignal,
    ApprovalPackage,
    ConfidenceBand,
    DiagnosisResult,
    EvidenceRecord,
    GateStatus,
    HypothesisRecord,
    HypothesisStatus,
    IncidentBundle,
    ObserveResult,
    Playbook,
    TaintLevel,
)


def test_config_files_load_cleanly():
    config_dir = Path("config")
    for name in ["model_config.yaml", "budgets.yaml", "redaction_patterns.yaml"]:
        data = yaml.safe_load((config_dir / name).read_text(encoding="utf-8"))
        assert isinstance(data, dict)


def test_incident_bundle_and_approval_package_schemas():
    now = datetime.now(timezone.utc)
    signal = AlertSignal(
        signal_id="sig-1",
        timestamp=now,
        source_system="airflow",
        component="downstream_mart",
        severity="CRITICAL",
        title="Row count drop",
        description="Mart row count dropped to 0",
    )
    bundle = IncidentBundle(bundle_id="b-1", signal=signal)
    assert bundle.bundle_id == "b-1"

    pkg = ApprovalPackage(
        package_id="pkg-1",
        bundle_id="b-1",
        generated_at=now,
        observe=ObserveResult(
            is_false_alarm=False,
            failure_class="02_schema_contract_change",
            severity="CRITICAL",
            first_affected_component="upstream_raw",
            rationale="Schema drift detected",
        ),
        diagnosis=DiagnosisResult(
            symptom_summary="Downstream mart empty",
            root_cause_summary="Upstream column renamed",
            confidence_score=0.85,
            confidence_band=ConfidenceBand.HIGH,
            hypotheses=[
                HypothesisRecord(
                    hypothesis_id="h-1",
                    statement="Upstream schema drift",
                    status=HypothesisStatus.CONFIRMED,
                    supporting_evidence_ids=["ev-1"],
                )
            ],
        ),
    )
    assert pkg.gate_status == GateStatus.PENDING_HUMAN_APPROVAL
    assert pkg.remediation_recommendation is None


def test_playbook_and_evidence_schemas():
    pb = Playbook(
        class_id="01_data_pipeline_failure",
        name="Data Pipeline Failure",
        description="Handles pipeline failures",
    )
    assert pb.min_independent_sources == 2
    ev = EvidenceRecord(
        evidence_id="ev-1",
        source="logs",
        tool_name="get_logs",
        collected_at=datetime.now(timezone.utc),
    )
    assert ev.taint == TaintLevel.UNTRUSTED_EXTERNAL
