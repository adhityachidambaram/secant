from __future__ import annotations

from schemas.approval_package import ObserveResult
from schemas.incident_bundle import IncidentBundle

_CLASS_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    ("02_schema_contract_change", ("schema", "column", "contract", "fingerprint")),
    ("05_auth_permissions_connectivity", ("401", "403", "auth", "permission", "key", "token", "iam")),
    ("03_sql_transformation_error", ("sql", "division by zero", "syntax", "query")),
    ("04_gcp_service_degradation", ("quota", "slot", "bigquery", "gcp", "503")),
    ("06_infra_config_change", ("terraform", "helm", "config", "env")),
    ("07_api_rate_limit_dependency", ("429", "rate limit", "timeout", "upstream api")),
    ("08_data_quality_source_condition", ("null", "duplicate", "quality", "malformed")),
    ("09_framework_app_code_defect", ("traceback", "exception", "assertion", "defect")),
    ("01_data_pipeline_failure", ("pipeline", "airflow", "dag", "row count", "task failed")),
]


def run_observe(bundle: IncidentBundle) -> ObserveResult:
    sig = bundle.signal
    text = f"{sig.title} {sig.description}".lower()
    is_false_alarm = bool(sig.metrics.get("self_recovered")) or sig.severity == "INFO"

    matched_class = "fallback"
    for class_id, keywords in _CLASS_KEYWORDS:
        if any(kw in text for kw in keywords):
            matched_class = class_id
            break

    first_comp = sig.component
    for node in bundle.lineage_nodes:
        if node.status in ("FAILED", "DEGRADED"):
            first_comp = node.node_id
            break

    return ObserveResult(
        is_false_alarm=is_false_alarm,
        grouped_alert_ids=[sig.signal_id, *sig.related_alerts],
        failure_class=matched_class,
        severity=sig.severity,
        first_affected_component=first_comp,
        rationale=(
            "Transient self-recovered signal; skipping deep investigation."
            if is_false_alarm
            else f"Classified as {matched_class} from signal '{sig.title}'."
        ),
    )
