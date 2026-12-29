"""Tests for the merge of the Court into the team pipeline."""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

import pytest

from agent.gate import StalePlan, record_decision
from agent.graph import run_secant
from agent.observe import _is_false_alarm
from schemas.incident_bundle import AlertSignal, IncidentBundle
from tools.adapter import to_court_folder

ROOT = Path(__file__).resolve().parent.parent


def _bundle(path: str) -> IncidentBundle:
    return IncidentBundle.model_validate(json.loads((ROOT / "bundles" / path).read_text()))


def test_every_package_carries_the_court_verdict_and_a_plan_hash():
    for f in sorted((ROOT / "bundles").glob("*.json")):
        b = IncidentBundle.model_validate(json.loads(f.read_text()))
        if b.manifest_overrides:
            continue  # the manifest-drift bundle refuses to start, by design
        pkg, trace, _ = run_secant(b)
        assert pkg.court is not None and "error" not in pkg.court, f.name
        assert pkg.plan_hash and len(pkg.plan_hash) == 64


def test_runs_are_repeatable_ids_do_not_change():
    b = _bundle("sample_01_upstream_schema.json")
    p1, t1, _ = run_secant(b)
    p2, t2, _ = run_secant(b)
    assert p1.package_id == p2.package_id and t1.trace_id == t2.trace_id and p1.plan_hash == p2.plan_hash


def test_trace_is_hash_chained():
    _, trace, _ = run_secant(_bundle("sample_01_upstream_schema.json"))
    prev = "0" * 64
    for st in trace.steps:
        assert st.prev_hash == prev and st.step_hash
        prev = st.step_hash


def test_gate_refuses_a_stale_plan_and_never_applies():
    pkg, _, _ = run_secant(_bundle("sample_01_upstream_schema.json"))
    rec = record_decision(pkg, "send_back", "Reviewer", "need the snapshot", pkg.plan_hash)
    assert rec["decision"] == "send_back" and "applies nothing" in rec["note"]
    with pytest.raises(StalePlan):
        record_decision(pkg, "approve", "Reviewer", "ok", "0" * 64)
    with pytest.raises(ValueError):
        record_decision(pkg, "apply", "Reviewer", "ok", pkg.plan_hash)


def test_court_caps_the_team_pipeline_band_when_no_test_supports_it():
    pkg, _, _ = run_secant(_bundle("sample_04_secret_leak.json"))
    order = {"LOW": 0, "MEDIUM": 1, "HIGH": 2}
    assert order[pkg.diagnosis.confidence_band.value] <= order[pkg.court["band"]]


def _sig(**kw):
    base = dict(signal_id="s", timestamp=datetime(2026, 12, 21, 10, tzinfo=timezone.utc), source_system="m", component="mart",
                severity="INFO", title="t", description="d")
    base.update(kw)
    return AlertSignal(**base)


def test_low_severity_alone_is_not_a_false_alarm():
    assert not _is_false_alarm(IncidentBundle(bundle_id="b", signal=_sig()))
    assert _is_false_alarm(IncidentBundle(bundle_id="b", signal=_sig(metrics={"self_recovered": True})))
    ok = IncidentBundle(bundle_id="b", signal=_sig(metrics={"observed": 1000.0}), reference={"expected": 1001.0})
    off = IncidentBundle(bundle_id="b", signal=_sig(metrics={"observed": 900.0}), reference={"expected": 1000.0})
    assert _is_false_alarm(ok) and not _is_false_alarm(off)


def test_adapter_writes_a_court_bundle_and_lists_its_assumptions(tmp_path):
    out = to_court_folder(_bundle("sample_01_upstream_schema.json"), tmp_path / "c")
    for n in ("alert.json", "jobs.json", "runs.json", "changes.json", "metrics.json", "assumptions.json"):
        assert (out / n).exists()
    assert json.loads((out / "assumptions.json").read_text())


def test_engine_code_names_no_tables():
    names = ("orders", "customers", "fx_used", "fx_reference", "payments")
    for f in [*(ROOT / "agent").glob("*.py"), *(ROOT / "harness").glob("*.py"), *(ROOT / "secant_court").glob("*.py")]:
        text = f.read_text(encoding="utf-8")
        for n in names:
            assert not re.search(rf"\b(FROM|JOIN)\s+{n}\b", text, re.I), f"{f.name} names table {n}"


def test_removed_parts_stay_removed():
    assert not (ROOT / "playbooks" / "10_silent_data_corruption.yaml").exists()
    checks = (ROOT / "harness" / "checks.py").read_text()
    assert "REDACTED_KEY_1" not in checks and '"tier" in' not in checks


def test_plan_auditor_records_every_tool_call_in_the_trace():
    _, trace, _ = run_secant(_bundle("sample_01_upstream_schema.json"))
    assert trace.audit_log and all(e.status in ("executed", "blocked_write", "blocked_cycle", "failed") for e in trace.audit_log)
