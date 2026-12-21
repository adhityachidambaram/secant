from datetime import datetime, timezone
import pytest

from guardrails.redactor import SemanticRedactor
from schemas.evidence import EvidenceRecord, ToolFailure
from schemas.incident_bundle import AlertSignal, IncidentBundle, LineageEdge, LineageNode
from tools.readonly_proxy import ReadOnlyToolProxy, ReadOnlyViolationError


def _sample_bundle() -> IncidentBundle:
    return IncidentBundle(
        bundle_id="test-bundle",
        signal=AlertSignal(
            signal_id="sig-1",
            timestamp=datetime.now(timezone.utc),
            source_system="airflow",
            component="downstream_mart",
            severity="CRITICAL",
            title="Row count drop",
            description="Dropped to 0",
        ),
        lineage_nodes=[
            LineageNode(node_id="upstream_raw", node_type="table", status="FAILED", schema_fingerprint="v2", prior_healthy_fingerprint="v1"),
            LineageNode(node_id="mid_stg", node_type="table", status="DEGRADED"),
            LineageNode(node_id="downstream_mart", node_type="table", status="FAILED"),
        ],
        lineage_edges=[
            LineageEdge(upstream_id="upstream_raw", downstream_id="mid_stg"),
            LineageEdge(upstream_id="mid_stg", downstream_id="downstream_mart"),
        ],
        fixtures={
            "logs": [{"component": "downstream_mart", "msg": "0 rows"}],
        },
        simulated_failures={"get_metrics": "HTTP 500 Internal Server Error"},
    )


def test_readonly_blocks_write_verbs():
    proxy = ReadOnlyToolProxy(_sample_bundle(), SemanticRedactor())
    for verb in ["delete_table", "update_config", "restart_service", "grant_iam", "redeploy_dag"]:
        with pytest.raises(ReadOnlyViolationError):
            proxy.invoke(verb)


def test_readonly_allows_read_verbs_and_isolates_failures():
    proxy = ReadOnlyToolProxy(_sample_bundle(), SemanticRedactor())
    ev = proxy.invoke("get_logs", component="downstream_mart")
    assert isinstance(ev, EvidenceRecord)
    assert ev.evidence_id == "ev-001"

    fail = proxy.invoke("get_metrics", component="downstream_mart")
    assert isinstance(fail, ToolFailure)
    assert "HTTP 500" in fail.reason


def test_lineage_edn_backtracking():
    proxy = ReadOnlyToolProxy(_sample_bundle(), SemanticRedactor())
    ev = proxy.invoke("get_lineage", target_node="downstream_mart")
    assert isinstance(ev, EvidenceRecord)
    assert ev.payload["earliest_divergent_node"] == "upstream_raw"
