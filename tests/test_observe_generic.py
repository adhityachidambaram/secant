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
