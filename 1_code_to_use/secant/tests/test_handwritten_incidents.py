"""Five made-up incidents, typed the way a person would write them down: two JSON files, loose files from four tools, spreadsheets with a Git log, and a note.
Nothing here comes from the benchmark's generators."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from agent.court import stay_a_lead_when_unread
from ingest.anything import meaning, read_any
from ingest.anything.measurements import Measured
from ingest.anything.sources import Found, walk
from secant_court import court

HERE = Path(__file__).parent / "handwritten"


@pytest.mark.parametrize("name, cause, words", [("one_file.json", "change:a81f3c2", "delivery_weight"), ("a_note", "change:PR-812", "stripe-python"), ("loose_files", "access:", "access"),
                                                ("quota.json", "change:cfg-551", "query bytes"), ("spreadsheets", "change:4be19a7c55", "region US")])
def test_the_cause_is_named_and_nothing_is_claimed_beyond_the_evidence(tmp_path, name, cause, words):
    answer = court.investigate(read_any(HERE / name, tmp_path / "read"))
    assert answer["root"].startswith(cause) and words in answer["root_summary"], (answer["root"], answer["root_summary"])
    assert answer["band"] == "LOW"
    harmless = {"change:77be910", "change:PR-815", "change:change-2", "change:change-3", "change:dep-90", "change:90aa1f0be3"} & set(answer["suspects"])
    assert harmless and answer["root"] not in harmless


def _read(tmp_path, bundle: dict) -> dict[str, object]:
    (tmp_path / "in.json").write_text(json.dumps(bundle), encoding="utf-8")
    out = read_any(tmp_path / "in.json", tmp_path / "read")
    return {name: json.loads((out / f"{name}.json").read_text(encoding="utf-8")) for name in ("alert", "jobs", "runs", "changes", "metrics", "source")}


def _bundle(error: str = "", state: str = "success", rows: tuple[int, ...] = (100, 102, 98, 101)) -> dict:
    days = [f"2026-12-{17 + i}" for i in range(len(rows))]
    runs = [dict(task="load_orders", run_date=d, state="success" if d != days[-1] else state, start_time=f"{d}T02:00:00Z", rows_written=n, **({"error": error} if error and d == days[-1] else {})) for d, n in zip(days, rows)]
    return dict(alert=dict(id="A-1", title="orders_report looks wrong", component="orders_report", triggered_at=f"{days[-1]}T06:00:00Z"),
                lineage=dict(load_orders=dict(produces=["raw_orders"], depends_on=[]), orders_report=dict(depends_on=["raw_orders"], produces=[])), executions=runs)


@pytest.mark.parametrize("name, value", [
    ("lineage", [["scans", "clean_scans"], ["clean_scans", "report"]]),
    ("topology", dict(edges=[["scans", "clean_scans"], ["clean_scans", "report"]])),
    ("dependencies", [{"from": "scans", "to": "clean_scans"}, {"from": "clean_scans", "to": "report"}]),
    ("dependencies", [["scans", "clean_scans"], ["clean_scans", "report"]])])
def test_pairs_of_names_are_dependencies(tmp_path, name, value):
    read = _read(tmp_path, dict(alert=dict(id="A-1", title="report looks wrong", component="report", triggered_at="2026-12-20T06:00:00Z"), **{name: value}))
    assert read["jobs"]["report"]["inputs"] == ["clean_scans"] and read["jobs"]["clean_scans"]["inputs"] == ["scans"] and not read["changes"]


def test_a_job_may_stand_between_its_source_and_its_target(tmp_path):
    (tmp_path / "in").mkdir()
    (tmp_path / "in" / "lineage.csv").write_text("source_table,target_table,job\nscans,stage,build_stage\nstage,facts,build_facts\n", encoding="utf-8")
    (tmp_path / "in" / "alert.json").write_text(json.dumps(dict(id="A-1", title="facts is short", table="facts", triggered_at="2026-12-20T06:00:00Z")), encoding="utf-8")
    jobs = json.loads((read_any(tmp_path / "in", tmp_path / "read") / "jobs.json").read_text(encoding="utf-8"))
    assert (jobs["build_facts"]["inputs"], jobs["build_facts"]["outputs"]) == (["stage"], ["facts"]) and jobs["build_stage"]["inputs"] == ["scans"]


def test_a_job_that_only_states_what_it_reads_and_writes_is_kept(tmp_path):
    jobs = _read(tmp_path, _bundle())["jobs"]
    assert jobs["load_orders"]["outputs"] == ["raw_orders"] and jobs["orders_report"]["inputs"] == ["raw_orders"]


@pytest.mark.parametrize("today, shown", [(12, True), (100, False)])
def test_a_row_count_of_a_run_can_show_damage_but_never_health(tmp_path, today, shown):
    metrics = _read(tmp_path, _bundle(rows=(100, 102, 98, today)))["metrics"]
    assert metrics == ({"raw_orders": {f"2026-12-{17 + i}": {"rows": n} for i, n in enumerate((100, 102, 98, today))}} if shown else {})


def test_a_run_that_ended_with_warnings_keeps_its_message(tmp_path):
    runs = _read(tmp_path, _bundle("the feed returned a cached file", "success_with_warnings"))["runs"]
    assert (runs[-1]["status"], runs[-1]["error"]) == ("SUCCESS_WITH_WARNINGS", "the feed returned a cached file")


@pytest.mark.parametrize("error, api", [
    ("429 Too Many Requests from api.partner-one.com; gave up", "api.partner-one.com"),
    ("timed out calling https://rates.partner.io/v2/day", "rates.partner.io"),
    ("403 Forbidden from api.partner-one.com", None),
    ("google.api_core.exceptions.BadRequest: 400 field weight changed", None),
    ("could not write to raw.orders", None)])
def test_an_error_may_name_the_service_a_job_calls(tmp_path, error, api):
    assert _read(tmp_path, _bundle(error, "failed"))["jobs"]["load_orders"]["api"] == api


def test_a_suspect_that_nobody_measured_keeps_the_answer_open():
    placed = {"T1": ("SUPPORTS", ""), "T2": ("SUPPORTS", ""), "T3": ("NOT_TESTABLE", "")}
    pkg = lambda **more: dict(verdict="LIKELY_CAUSE", root="job:x", band="MEDIUM", confidence=0.55, suspects={"job:x": dict(verdict="PLAUSIBLE", tests={"T8": ("SUPPORTS", "")}), "change:c": dict(verdict="NOT_TESTABLE", tests={**placed, **more})})
    note = dict(understood=dict(run=20, change=1), left_over=0)
    stay_a_lead_when_unread(open_ := pkg(), note)
    assert open_["band"] == "LOW" and "rule out c" in open_["confidence_caps"][0]["why"]
    stay_a_lead_when_unread(ran_since := pkg(T1h=("NOT_TESTABLE", "its job ran normally 9 times since")), note)
    stay_a_lead_when_unread(own_format := pkg(), {})
    assert ran_since["band"] == own_format["band"] == "MEDIUM"


def test_an_entry_of_a_timeline_is_a_change_or_something_that_happened():
    assert meaning.tells_a_change("PR #812 merged: bump the client from 7.9 to 8.0")
    assert not meaning.tells_a_change("load_orders failed after the upgrade") and meaning.tells_a_failure("load_orders failed after the upgrade")


def test_labels_alone_are_no_record():
    found = Found()
    walk({"labels": {"team": "data"}}, ("thing",), found, None)
    assert not found.records


def test_a_count_for_a_table_with_real_measurements_is_not_needed():
    m = Measured(None, "report", "2026-12-20")
    m.tables["raw"] = {"2026-12-20": dict(rows=5, mean=1.0)}
    m.count("raw", "2026-12-19", 100)
    m.count("raw", "2026-12-20", 5)
    m.finish()
    assert m.tables["raw"] == {"2026-12-20": dict(rows=5, mean=1.0)}
