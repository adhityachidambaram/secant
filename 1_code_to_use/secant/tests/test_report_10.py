"""Report 10, item 1: one story everywhere. When the Court can't settle a day, the result file doesn't call it a false alarm, nothing is offered to
fix, and the page shows the impact as not known, never "No impact"."""
from agent.graph import merge_observation
from schemas.approval_package import ObserveResult


def _seen(false_alarm: bool, severity: str = "INFO") -> ObserveResult:
    return ObserveResult(is_false_alarm=false_alarm, grouped_alert_ids=["a1"], failure_class="value_mismatch", severity=severity,
                         first_affected_component="report", rationale="Transient self-recovered signal")


def test_a_day_the_court_cannot_settle_is_no_false_alarm_in_the_result_file():
    court = dict(verdict="INSUFFICIENT_EVIDENCE", outcome="TOTAL_AGREES_PARTS_DO_NOT", root=None, why="the parts don't agree",
                 severity=dict(level="UNKNOWN", reason="the parts don't agree"))
    out = merge_observation(_seen(True), court)
    assert out.is_false_alarm is False
    assert out.severity != "INFO"
    assert out.rationale.startswith("Impact not known")


def test_a_real_false_alarm_stays_one():
    court = dict(verdict="FALSE_ALARM", outcome="NO_INCIDENT", root=None, why="the report matches the ledger", severity=dict(level="NONE"))
    out = merge_observation(_seen(True), court)
    assert out.is_false_alarm is True and out.severity == "INFO"


def test_a_lead_the_court_found_is_no_false_alarm_either():
    court = dict(verdict="LIKELY_CAUSE", outcome="TOTAL_AGREES_PARTS_DO_NOT", root="job:loader", why="a part is gone and made up by another",
                 severity=dict(level="SEV2", reason="a part is gone"))
    out = merge_observation(_seen(True), court)
    assert out.is_false_alarm is False
