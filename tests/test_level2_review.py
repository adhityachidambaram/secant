"""End-to-end tests for Level 2 decisions and measured replay."""
from types import SimpleNamespace

import pytest

from agent.gate import plan_hash_of, record_decision, replay_obstacle
from agent.graph import run_secant
from report.html_renderer import render_approval_html
from secant_court import remedy
from tools.evidence_folder import load_bundle


@pytest.fixture(scope="module")
def sql():
    return run_secant(load_bundle("bundles/full_03_sql_error"), level=2)


def test_final_class_impact_and_evidence(sql):
    package, trace, _ = sql
    plan = package.remediation_recommendation
    assert package.observe.failure_class == "03_sql_transformation_error"
    assert plan.impact["reported_minus_ledger"] == pytest.approx(-1050.53)
    assert plan.impact["sla"]["breached"]
    assert package.court["suspects"][package.court["root"]]["evidence"] in package.justification
    assert trace.usage.process_cpu_seconds > 0 and trace.usage.court_tool_calls > 0


def test_inverse_diff_swaps_the_edits(sql):
    package, _, state = sql
    step = package.remediation_recommendation.steps[0]
    def edits(patch, sign):
        return [line[1:] for line in patch.splitlines()[2:] if line.startswith(sign)]
    assert edits(step.patch, "+") == edits(step.reverse_patch, "-") != []
    assert edits(step.patch, "-") == edits(step.reverse_patch, "+") != []
    assert "Review inverse diff" in render_approval_html(package, state.evidence_store)
    assert replay_obstacle(package) is None


def test_failed_replay_blocks_only_approval(sql):
    original, _, state = sql
    package = original.model_copy(deep=True)
    package.remediation_recommendation.replay.passes = False
    package.plan_hash = plan_hash_of(package)
    assert 'value="approve"' not in render_approval_html(package, state.evidence_store)
    with pytest.raises(ValueError, match="Replay failed"):
        record_decision(package, "approve", "test", "reviewed", package.plan_hash)
    for decision in ("send_back", "reject"):
        assert record_decision(package, decision, "test", "replay failed", package.plan_hash)["decision"] == decision


@pytest.mark.parametrize("target,result,passes", [(100, 95, False), (100, 100.25, True), (0, 0, True), (0, 1, False)])
def test_multiple_causes_still_require_full_tolerance(monkeypatch, target, result, passes):
    monkeypatch.setattr(remedy, "rebuild", lambda *args: (result, None))
    bundle = SimpleNamespace(alert={"day": "day", "observed": 80})
    pkg = {"reference": {"kind": "independent ledger", "value": target, "within": .005}, "others_confirmed": ["second"]}
    assert remedy._replayed(bundle, pkg, {"job": "query"}, [])["passes"] is passes


def test_weak_evidence_cannot_authorize_a_template():
    package, _, _ = run_secant(load_bundle("bundles/sample_05_weak_evidence.json"), level=2)
    assert replay_obstacle(package)
    assert not package.remediation_recommendation or not package.remediation_recommendation.steps


def test_absent_and_inconclusive_table_metrics_are_distinct(monkeypatch):
    from secant_court import verify
    monkeypatch.setattr(verify.health, "abnormal", lambda *_: None)
    bundle = SimpleNamespace(metrics={"seen": {"day": {"rows": 12}}})
    status, reason = verify._tables(bundle, {"tables": ["seen", "missing"], "day": "day"})
    assert status == verify.CANNOT_TELL
    assert "no measurements for missing" in reason
    assert "measurements inconclusive for seen" in reason
