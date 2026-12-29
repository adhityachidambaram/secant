"""Two request signs added after the last training, the rule for naming nothing, and the higher bar for certainty (Phase 7)."""
from pathlib import Path

from secant_court import signs
from secant_court.paths import Span, follow

SINCE = 100.0


def _calls(asks: int, before: float = 0.004, after: float = 0.004, fails_after: bool = False) -> list[Span]:
    """front asks store, `asks` times a request from SINCE on and once before; store's own work takes `before`, then `after` seconds."""
    found = []
    for i in range(200):
        at, later, trace = float(i), i >= SINCE, f"r{i}"
        n = asks if later else 1
        own = after if later else before
        t = at + 0.002
        for k in range(n):
            found.append(Span(trace, "store", t, own, 200, f"s{k}", "f"))
            t += own + 0.001
        failed = later and fails_after
        found.append(Span(trace, "front", at, t - at + 0.001, 500 if failed else 200, "f", ""))
    return found


def test_a_service_that_asks_the_same_one_many_times_in_one_request_shows_it():
    ways = follow(_calls(asks=10), SINCE)
    assert ways["front"].repeats > 2 and ways["store"].repeats == 0


def test_asking_a_little_more_often_is_no_sign():
    ways = follow(_calls(asks=2), SINCE)
    assert ways["front"].repeats == 0


def test_an_answer_that_became_far_quicker_and_is_followed_by_its_askers_failure_points_at_the_one_that_answered():
    ways = follow(_calls(asks=1, before=0.02, after=0.002, fails_after=True), SINCE)
    assert ways["store"].spoiled == 1.0 and ways["front"].spoiled == 0.0


def test_failures_after_an_answer_as_quick_as_ever_point_nowhere_new():
    ways = follow(_calls(asks=1, before=0.02, after=0.02, fails_after=True), SINCE)
    assert ways["store"].spoiled == 0.0


def test_every_quiet_sign_is_learned_and_none_of_them_alone_makes_an_answer_certain():
    learned = signs._learned()["weights"]
    w = dict(zip(signs.NAMES, signs.weights()))
    assert set(signs.QUIET) <= set(learned) and set(signs.NAMES) == set(learned) and not set(signs.QUIET) & set(signs.PLAIN)
    assert all(w[name] == learned[name] for name in learned)


def test_certainty_needs_a_belief_of_at_least_098():
    assert signs.sure_from() >= 0.98


def _incident(tmp_path, factor: float):
    import json
    from datetime import datetime, timezone
    clock = lambda s: datetime.fromtimestamp(1_798_300_000 + s, timezone.utc).replace(tzinfo=None).isoformat()
    folder = tmp_path / f"inc{factor}"
    folder.mkdir()
    (folder / "alert.json").write_text(json.dumps(dict(id="inc", node="shop", day=clock(0)[:10], fired_at=clock(40), started_at=clock(30), kind="service", summary="shop is slow")), encoding="utf-8")
    (folder / "jobs.json").write_text("{}", encoding="utf-8")
    rows = ["time,shop_cpu,shop_latency-50,stock_cpu,stock_latency-50"]
    for i in range(60):
        later = i >= 30
        rows.append(f"{1_798_300_000 + i},{0.20 + 0.001 * (i % 3)},{0.010 + 0.0001 * (i % 3)},{(0.30 * (factor if later else 1)) + 0.001 * (i % 3)},{0.008 + 0.0001 * (i % 3)}")
    (folder / "telemetry.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    return folder


def test_a_measure_a_little_out_of_its_range_names_no_cause_and_one_that_tripled_does(tmp_path):
    from secant_court import court
    small, large = court.investigate(_incident(tmp_path, 1.3)), court.investigate(_incident(tmp_path, 3.0))
    assert small["verdict"] == "INSUFFICIENT_EVIDENCE"
    assert large["verdict"] == "LIKELY_CAUSE" and large["root"] == "service:stock"


def test_the_approval_package_carries_the_initial_signal_the_evidence_status_the_justification_and_the_tool_calls():
    import json
    from agent.graph import run_secant
    from schemas.incident_bundle import IncidentBundle
    folder = next(p for p in sorted((Path(__file__).resolve().parents[1] / "bundles").glob("*.json")))
    package, _, _ = run_secant(IncidentBundle.model_validate(json.loads(folder.read_text(encoding="utf-8"))))
    assert package.initial_signal and package.initial_signal["title"]
    assert package.evidence_status["status"] in ("supported", "partly supported", "unsupported")
    assert package.tool_calls["total"] >= 0 and "blocked" in package.tool_calls
    assert package.justification is None if package.remediation_recommendation is None else package.justification.startswith("Proposed because")


def test_no_justification_when_the_court_only_escalates():
    from agent.gate import justification
    from schemas.approval_package import DiagnosisResult, RemediationRecommendation
    d = DiagnosisResult.model_construct(verified_claims=[{"evidence_id": "ev-1"}], root_cause_summary="Court: job x failed.")
    escalate = RemediationRecommendation(proposed_change="The evidence does not settle the cause, so no fix is proposed.", blast_radius="none", rollback_plan="Nothing applied.")
    fix = RemediationRecommendation(proposed_change="Pin the schema.", target_file="models/x.sql", blast_radius="x", rollback_plan="Revert.")
    assert justification(d, None) is None and justification(d, escalate) is None
    assert justification(d, fix) == "Proposed because Court: job x failed; supported by evidence ev-1."


def test_secant_s_own_fix_first_and_the_team_s_template_only_where_the_court_has_none():
    from agent.graph import chosen_remedy
    from schemas.approval_package import RemediationRecommendation
    fix = RemediationRecommendation(proposed_change="Pin the schema.", target_file="models/x.sql", blast_radius="x", rollback_plan="Revert.")
    escalate = RemediationRecommendation(proposed_change="The evidence does not settle the cause, so no fix is proposed.", validation_plan=["Check again once this is known: logs"],
                                         blast_radius="none", rollback_plan="Nothing applied.")
    template = RemediationRecommendation(proposed_change="[PROPOSED — NOT EXECUTED] Align the schema.", target_file="mart", blast_radius="mart", rollback_plan="Revert.")
    assert chosen_remedy(None, template) is None  # level 1, or the Court did not run
    assert chosen_remedy(fix, template) is fix
    used = chosen_remedy(escalate, template)
    assert used.proposed_change == template.proposed_change and used.only_if.startswith("The evidence does not settle") and "logs" in used.only_if
    assert chosen_remedy(escalate, None) is None


def test_a_service_that_asks_again_after_a_good_answer_is_found_and_a_retry_after_a_failure_is_not():
    from secant_court.paths import Span, asks_again
    def made(again_from: int, status: int) -> list:
        spans = []
        for i in range(40):
            t = float(i)
            spans.append(Span(f"t{i}", "front", t, 0.05, id=f"a{i}"))
            spans.append(Span(f"t{i}", "store", t + 0.01, 0.005, status=status if i >= again_from else 200, id=f"b{i}", parent=f"a{i}"))
            if i >= again_from and i % 3 == 0:  # one request in three asks the store again
                spans.append(Span(f"t{i}", "store", t + 0.02, 0.005, status=200, id=f"c{i}", parent=f"a{i}"))
        return spans
    assert set(asks_again(made(20, 200), 20.0)) == {"front"}
    assert asks_again(made(20, 500), 20.0) == {}  # asking again after a failure is a retry
