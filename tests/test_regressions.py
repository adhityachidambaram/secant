from __future__ import annotations

from datetime import datetime, timezone

from agent.graph import run_secant
from harness.checks import evaluate_hypotheses
from schemas.evidence import EvidenceRecord, HypothesisRecord, HypothesisStatus
from schemas.incident_bundle import AlertSignal, IncidentBundle


def test_quiet_incident_no_stagnation_crash() -> None:
    bundle = IncidentBundle(
        bundle_id="reg-quiet-01",
        signal=AlertSignal(
            signal_id="sig-quiet-01",
            source_system="monitor",
            title="Revenue mismatch",
            description="Dashboard revenue is lower than ledger",
            severity="HIGH",
            component="revenue_mart",
            timestamp=datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc),
        ),
    )
    package, _trace, _state = run_secant(bundle)
    assert package.diagnosis.confidence_score <= 0.45


def test_unrelated_upstream_schema_not_confirmed() -> None:
    hyps = [
        HypothesisRecord(
            hypothesis_id="h-1",
            statement="Upstream schema change caused the failure",
        )
    ]
    evs = {
        "ev-1": EvidenceRecord(
            evidence_id="ev-1",
            tool_name="get_lineage",
            source="lineage_api",
            payload={
                "earliest_divergent_node": "unrelated_table",
                "nodes": [{"id": "unrelated_table", "schema_changed": False}],
            },
            raw_snippet="unrelated_table",
            collected_at=datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc),
        )
    }
    res = evaluate_hypotheses(
        hyps,
        evs,
        datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc),
        involved_components={"revenue_mart", "orders"},
    )
    assert res[0].status == HypothesisStatus.INCONCLUSIVE


def test_oom_not_refuted_when_memory_metric_missing() -> None:
    hyps = [
        HypothesisRecord(
            hypothesis_id="h-oom",
            statement="Worker OOM caused job failure",
        )
    ]
    evs = {
        "ev-1": EvidenceRecord(
            evidence_id="ev-1",
            tool_name="get_metrics",
            source="metrics_api",
            payload={"metrics": {"slot_utilization": 0.40}},
            raw_snippet="slot_utilization: 0.40",
            collected_at=datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc),
        )
    }
    res = evaluate_hypotheses(
        hyps,
        evs,
        datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc),
        involved_components={"worker"},
    )
    assert res[0].status == HypothesisStatus.INCONCLUSIVE


def test_signal_redacted_at_intake() -> None:
    bundle = IncidentBundle(
        bundle_id="reg-redact-01",
        signal=AlertSignal(
            signal_id="sig-redact-01",
            source_system="monitor",
            title="Auth fail for alice@example.com",
            description="Login failed for alice@example.com",
            severity="HIGH",
            component="api_gw",
            timestamp=datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc),
        ),
    )
    package, _trace, _state = run_secant(bundle)
    assert "alice@example.com" not in package.diagnosis.symptom_summary
    assert "<REDACTED_EMAIL_1>" in package.diagnosis.symptom_summary
