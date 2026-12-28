"""Without a ledger nobody outside says which number is right. The Court can still show what moved it, but it settles much less."""
import json
import random
import statistics
from datetime import date, timedelta

import duckdb
import pytest

from bench.publish import take_the_ledger_out
from bench.scenarios import company, forge, movers, outages, redteam
from secant_court import court, remedy

NO_LEDGER = frozenset({"LEDGER"})


@pytest.mark.parametrize("seed, case", [(513320, "real_one_to_many"), (758921, "real_reinhart")])
def test_an_unusual_day_alone_settles_nothing(tmp_path, seed, case):
    """Usual rows in the table bring the usual total back. That is as true of a quiet day at the shop as of a fault."""
    forge.build(tmp_path / "case", seed, case, hard=True, n_decoys=2)
    pkg = court.investigate(tmp_path / "case", disable=NO_LEDGER)
    assert pkg["band"] == "LOW" and any("real business" in c["why"] for c in pkg["confidence_caps"])


@pytest.mark.parametrize("seed, case", [(260008, "circleci_stats"), (554318, "travis_images")])
def test_a_missing_report_that_rebuilds_to_its_usual_number_is_traced_to_what_stopped_it(tmp_path, seed, case):
    key = outages.build(tmp_path / "case", seed, case)
    pkg = court.investigate(tmp_path / "case", disable=NO_LEDGER)
    assert pkg["root"] in key["accept"] and pkg["band"] == "MEDIUM"


@pytest.mark.parametrize("seed, family", [(540225, "duplicates+new_kind"), (629028, "duplicates+new_kind"), (101, "bad_edit+legit_edit"), (101, "wrong_unit+legit_edit")])
def test_a_change_that_moves_the_number_is_a_lead_until_somebody_knows_the_right_number(tmp_path, seed, family):
    movers.build(tmp_path / "case", seed, family)
    pkg = court.investigate(tmp_path / "case", disable=NO_LEDGER)
    undone = [s["tests"]["T5"] for s in pkg["suspects"].values() if "T5" in s["tests"]]
    assert pkg["band"] == "LOW" and any(outcome == "NOT_TESTABLE" for outcome, _ in undone) and all(outcome != "SUPPORTS" for outcome, _ in undone)


def test_the_undo_is_prepared_on_a_condition_that_only_the_owner_can_confirm(tmp_path):
    key = forge.build(tmp_path / "case", 5, "sql_change")
    pkg = court.investigate(tmp_path / "case", disable=NO_LEDGER)
    plan, question = remedy.recommend(tmp_path / "case", pkg), pkg["next_checks"][0]["check"]
    assert (pkg["root"], pkg["band"]) == (key["cause"], "LOW") and "meant to move the report by" in question and key["cause"] in question
    assert plan["only_if"].startswith(f"Only if {key['cause']} was not meant") and plan["patch"] and plan["validation"]["passes"] and plan["risk"]["reasons"][0] == "The cause is only a lead."
    assert remedy.recommend(tmp_path / "case", court.investigate(tmp_path / "case"))["only_if"] is None


def test_no_plan_is_prepared_when_more_than_one_thing_moved_the_number(tmp_path):
    movers.build(tmp_path / "case", 101, "wrong_unit+legit_edit")
    assert not remedy.recommend(tmp_path / "case", court.investigate(tmp_path / "case", disable=NO_LEDGER))["steps"]


def test_a_number_that_corrected_itself_is_a_false_alarm_nobody_confirmed(tmp_path):
    forge.build(tmp_path / "case", 856927, "pipeline_failure", false_alarm=True)
    alert, pkg = json.loads((tmp_path / "case" / "alert.json").read_text(encoding="utf-8")), court.investigate(tmp_path / "case", disable=NO_LEDGER)
    claim = next(c for c in pkg["claims"] if c["claim_type"] == "agreement")
    assert (pkg["verdict"], pkg["band"], pkg["calibrated_p"]) == ("FALSE_ALARM", "MEDIUM", None)
    assert claim["status"] == "VERIFIED" and f"{alert['observed']:,.2f}" in claim["text"] and "ran again" in claim["text"] and "ledger" not in pkg["severity"]["reason"]


def test_words_shared_with_the_error_prove_nothing_once_the_job_runs_with_the_change_in_place(tmp_path):
    key = forge.build(tmp_path / "case", 7, "schema_change")
    redteam.attack(tmp_path / "case", key, "misleading_commit", random.Random(7))
    pkg = court.investigate(tmp_path / "case", disable=NO_LEDGER)
    outcome, why = pkg["suspects"]["change:c-mis"]["tests"]["LINK"]
    assert pkg["causes"] == [key["cause"]] and outcome == "NOT_TESTABLE" and "still in place" in why


def test_a_report_that_one_undo_builds_again_is_repaired_whatever_its_number(tmp_path):
    """On this busy day the rebuilt number is 8% above the usual level. The number the copy gave is the goal, not the usual level."""
    key = forge.build(tmp_path / "case", 7, "schema_change")
    pkg = court.investigate(tmp_path / "case", disable=NO_LEDGER)
    plan, usual = remedy.recommend(tmp_path / "case", pkg), pkg["reference"]["value"]
    goal = next(c for c in plan["checks"] if c["id"] == "total")
    assert pkg["causes"] == [key["cause"]] and pkg["repair"]["status"] == "restored" and not pkg["repair"]["undecided"] and not pkg["next_checks"]
    assert goal["value"] == plan["validation"]["result"] == pkg["repair"]["value"] and goal["value"] > usual * (1 + pkg["reference"]["within"])
    assert plan["validation"]["passes"] and "can be built again" in plan["validation"]["why"]
    assert plan["impact"]["sla"]["breached"]
    assert plan["risk"]["reasons"] == ["The cause is likely, not proven.", "The SLA was breached. Notify downstream owners before republishing."]


def test_the_ablation_switch_equals_a_folder_without_the_file(tmp_path):
    forge.build(tmp_path / "case", 5, "sql_change")
    switched = court.investigate(tmp_path / "case", disable=NO_LEDGER)
    (tmp_path / "case" / "ledger.json").unlink()
    alert = json.loads((tmp_path / "case" / "alert.json").read_text(encoding="utf-8"))
    (tmp_path / "case" / "alert.json").write_text(json.dumps({k: v for k, v in alert.items() if k != "expected"}), encoding="utf-8")
    without = court.investigate(tmp_path / "case")
    assert all(switched[k] == without[k] for k in ("verdict", "band", "root", "suspects", "reference", "repair", "missing_evidence"))


@pytest.mark.parametrize("days, stores", [(20, 3), (70, 12), (400, 8)])
def test_a_report_with_many_rows_a_day_is_held_against_its_usual_total(tmp_path, days, stores):
    """The usual level is the usual total of a day, not a usual row, and a long history doesn't break the arithmetic."""
    folder, last = tmp_path / "case", date(2026, 12, 20)
    folder.mkdir()
    old = "SELECT day, store, SUM(amount) AS revenue FROM raw_sales GROUP BY day, store"
    new = "SELECT day, store, SUM(amount) AS revenue FROM raw_sales WHERE amount < 60 GROUP BY day, store"
    with duckdb.connect(folder / "snapshot.duckdb") as con:
        con.execute(f"CREATE TABLE raw_sales AS SELECT strftime(DATE '{last}' - CAST(d AS INTEGER), '%Y-%m-%d') AS day, 'store_' || s AS store, CAST(40 + (d * 7 + s * 11 + k * 5) % 41 AS DOUBLE) AS amount "
                    f"FROM range({days}) d(d), range({stores}) s(s), range(6) k(k)")
        con.execute(f"CREATE TABLE store_revenue AS {old.replace('GROUP', f"WHERE day < '{last}' GROUP")} UNION ALL {new.replace('GROUP', f"AND day = '{last}' GROUP")}")
        totals = dict(con.execute("SELECT day, SUM(revenue) FROM store_revenue GROUP BY day").fetchall())
    files = dict(alert=dict(id="a1", day=str(last), node="revenue_page", fired_at=f"{last}T08:00:00", kind="value_mismatch", metric="revenue", observed=totals[str(last)]),
                 jobs=dict(load_sales=dict(inputs=[], outputs=["raw_sales"]), build_store_revenue=dict(inputs=["raw_sales"], outputs=["store_revenue"]), revenue_page=dict(inputs=["store_revenue"], outputs=[])),
                 runs=[dict(job=j, day=str(last - timedelta(days=d)), status="SUCCESS", start=f"{last - timedelta(days=d)}T0{h}:00:00") for d in range(15) for h, j in enumerate(("load_sales", "build_store_revenue", "revenue_page"), 1)],
                 changes=[dict(id="c1", at=f"{last - timedelta(days=1)}T18:00:00", kind="sql", target="build_store_revenue", summary="Leave out large sales", before=old, after=new)],
                 sql=dict(build_store_revenue=new), metrics={}, ledger={})
    for name, value in files.items():
        (folder / f"{name}.json").write_text(json.dumps(value), encoding="utf-8")
    pkg = court.investigate(folder)
    usual = statistics.median(v for day, v in totals.items() if str(last - timedelta(days=60)) <= day < str(last))
    assert pkg["reference"]["value"] == pytest.approx(usual, rel=0.001) and pkg["root"] == "change:c1" and pkg["band"] == "LOW"


@pytest.mark.parametrize("case", ["sign", "peak_and_discount"])
def test_the_change_that_moved_a_number_known_to_be_wrong_comes_before_its_neighbours(tmp_path, case):
    """An older deploy has more circumstance against it. Undoing the new edit moves the total, and its text promised that nothing would change."""
    key = company.build(tmp_path / "case", 7, case)
    pkg = court.investigate(take_the_ledger_out(tmp_path / "case"))
    assert (pkg["root"], pkg["band"]) == (key["cause"], "LOW") and "moves the total" in pkg["suspects"][key["cause"]]["tests"]["T5"][1]


@pytest.mark.parametrize("case", ["quiet", "reordered"])
def test_an_alert_with_nothing_behind_it_says_there_is_nothing_to_compare_with(tmp_path, case):
    """Examiner report 7: without a ledger, a day that looks usual is "nothing to compare with", never "all is well"."""
    company.build(tmp_path / "case", 7, case)
    pkg = court.investigate(take_the_ledger_out(tmp_path / "case"))
    assert (pkg["verdict"], pkg["outcome"], pkg["band"], pkg["root"]) == ("INSUFFICIENT_EVIDENCE", "NOTHING_TO_COMPARE", "LOW", None) and "not ruled out" in pkg["why"]


def test_a_number_that_a_later_run_replaced_is_no_longer_an_incident(tmp_path):
    key = forge.build(tmp_path / "case", 502, "pipeline_failure", false_alarm=True, n_decoys=1)
    redteam.attack(tmp_path / "case", key, "false_alarm_misleading", random.Random(502))
    pkg = court.investigate(take_the_ledger_out(tmp_path / "case"))
    assert pkg["verdict"] == "FALSE_ALARM" and pkg["band"] != "HIGH"


def test_the_usual_level_does_not_clear_a_change_when_the_alert_says_the_number_is_wrong(tmp_path):
    for seed in range(1, 5):
        key = forge.build(tmp_path / str(seed), seed, "data_quality")
        pkg = court.investigate(take_the_ledger_out(tmp_path / str(seed)))
        assert pkg["suspects"][key["cause"]]["verdict"] != "CLEARED" and not (pkg["band"] != "LOW" and pkg["root"] != key["cause"])


def test_a_recent_change_that_could_not_be_tried_keeps_the_question_open(tmp_path):
    """The number looks like other days, and one new change went to a job whose output nobody measures. It can't be undone on the copy, so the alert stays open."""
    company.build(tmp_path / "case", 7, "quiet")
    folder = take_the_ledger_out(tmp_path / "case")
    alert, changes = (json.loads((folder / f"{name}.json").read_text(encoding="utf-8")) for name in ("alert", "changes"))
    changes.append(dict(id="new-1", at=f"{alert['fired_at'][:10]}T00:20:00", kind="config", target="load_reference", summary="Other worker image"))
    (folder / "changes.json").write_text(json.dumps(changes), encoding="utf-8")
    pkg = court.investigate(folder)
    assert pkg["verdict"] != "FALSE_ALARM" and pkg["band"] == "LOW"


def test_a_new_change_to_the_page_alone_is_named_when_there_is_nothing_to_compare_with(tmp_path):
    company.build(tmp_path / "case", 7, "quiet")
    folder = take_the_ledger_out(tmp_path / "case")
    pkg = court.investigate(folder)
    page = [c["id"] for c in json.loads((folder / "changes.json").read_text(encoding="utf-8")) if "dashboard" in c["target"] and c["at"] > "2026-12-20"]
    assert page and pkg["outcome"] == "NOTHING_TO_COMPARE" and all(f"change:{i}" in pkg["why"] for i in page)


def test_a_second_run_that_still_carries_the_fault_is_not_called_corrected(tmp_path):
    """The number in the alert was replaced, by another wrong one: the change that moves the total is still in place."""
    key = forge.build(tmp_path / "case", 5, "sql_change")
    folder = take_the_ledger_out(tmp_path / "case")
    alert, runs = (json.loads((folder / f"{name}.json").read_text(encoding="utf-8")) for name in ("alert", "runs"))
    again = [dict(r, start=f"{alert['day']}T23:30:00") for r in runs if r["day"] == alert["day"]]
    (folder / "alert.json").write_text(json.dumps({**alert, "observed": alert["observed"] * 1.07}), encoding="utf-8")
    (folder / "runs.json").write_text(json.dumps(runs + again), encoding="utf-8")
    pkg = court.investigate(folder)
    assert (pkg["verdict"], pkg["root"]) != ("FALSE_ALARM", None) and pkg["suspects"][key["cause"]]["verdict"] != "CLEARED"
