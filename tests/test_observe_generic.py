from agent.observe import classify_signal
from schemas.incident_bundle import IncidentBundle
import json
from pathlib import Path


def _load(name):
    return IncidentBundle.model_validate(json.loads(Path(f"bundles/{name}.json").read_text(encoding="utf-8")))


def test_every_sample_gets_a_class_without_keyword_table():
    for p in Path("bundles").glob("*.json"):
        cls, score = classify_signal(IncidentBundle.model_validate(json.loads(p.read_text(encoding="utf-8"))))
        assert isinstance(cls, str) and score >= 0


def test_schema_fingerprint_change_routes_to_schema_playbook():
    cls, _ = classify_signal(_load("sample_01_upstream_schema"))
    assert cls == "02_schema_contract_change"


def test_unrelated_text_falls_back():
    b = _load("sample_07_unseen_class")
    b.signal.title, b.signal.description = "zzz qqq", "xxx yyy"
    cls, _ = classify_signal(b)
    assert cls == "fallback"


def test_varied_wording_classifies_accurately():
    from datetime import datetime, timezone
    from schemas.incident_bundle import AlertSignal

    cases = [
        (
            "BigQuery slot quota exhausted in us-central1",
            "Regional GCP query capacity degraded due to slot exhaustion",
            "gcp_service",
            "04_gcp_service_degradation",
        ),
        (
            "SQL transformation join dropped rows",
            "Revenue mart query produced wrong totals after SQL join change",
            "revenue_mart",
            "03_sql_transformation_error",
        ),
        (
            "401 unauthorized token rejected",
            "Service account credentials expired causing permission denied",
            "auth_proxy",
            "05_auth_permissions_connectivity",
        ),
        (
            "Silent data corruption in revenue ledger",
            "Reconciliation gap found between orders and payments",
            "revenue_mart",
            "08_data_quality_source_condition",  # playbook 10 removed; silent errors route here and the Court decides
        ),
    ]
    for idx, (title, desc, comp, expected) in enumerate(cases):
        b = IncidentBundle(
            bundle_id=f"varied-{idx}",
            signal=AlertSignal(
                signal_id=f"sig-v-{idx}",
                source_system="monitor",
                component=comp,
                severity="HIGH",
                title=title,
                description=desc,
                timestamp=datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc),
            ),
        )
        cls, score = classify_signal(b)
        assert cls == expected, f"Expected {expected}, got {cls} (score={score})"

