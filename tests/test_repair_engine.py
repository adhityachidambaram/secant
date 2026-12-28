"""The engine that decides guilt: possible worlds of undos and mends, judged by the ledger."""
import json
from math import isclose, log

import duckdb
import pytest

pytestmark = pytest.mark.slow

from bench.scenarios import forge, movers, outages, redteam
from secant_court import court, remedy, verify
from secant_court.edits import chain_to, smallest_group, turning_points, undo_edit
from secant_court.next_step import bits
from secant_court.oddrows import _Shift, unusual_rows
from secant_court.sqlguard import same_meaning
from secant_court.tolerance import tolerance, usual_gap

REAL = [f for f, plan in {**movers.FAMILIES, **movers.LATER}.items() if plan.real_incident]


@pytest.fixture(scope="module")
def heard(tmp_path_factory):
    """Build an incident once and hear it once, however many tests look at it."""
    seen = {}

    def get(family, seed=101):
        if (family, seed) not in seen:
            folder = tmp_path_factory.mktemp("movers") / "case"
            seen[family, seed] = (folder, movers.build(folder, seed, family), court.investigate(folder))
        return seen[family, seed]
    return get


def named(pkg):
    return {pkg["root"], *pkg["others_confirmed"], *pkg["others_plausible"]}


# a change that moves the number is not guilty for that ---------------------------------------------------------------------------------
@pytest.mark.parametrize("family", REAL)
def test_the_fault_is_named_and_no_innocent_change_is_blamed(heard, family):
    _, key, pkg = heard(family)
    assert pkg["root"] == key["cause"] or pkg["root"] == key["also"]
    assert {x for x in (key["cause"], key["also"]) if x} <= named(pkg)
    blamed = {pkg["root"], *pkg["others_confirmed"]} if pkg["verdict"] == "ROOT_CAUSE" else {pkg["root"]}
    assert not blamed & set(key["innocent"])


@pytest.mark.parametrize("family", [f for f in movers.FAMILIES if f not in REAL])
def test_a_legitimate_change_alone_is_a_false_alarm(heard, family):
    assert heard(family)[2]["verdict"] == "FALSE_ALARM"


def test_the_old_rule_blames_the_innocent_change(heard):
    """Kept as an ablation: with 'every change that moves the number is guilty', the same incident convicts a colleague."""
    folder, key, pkg = heard("bad_edit+legit_edit")
    old = court.investigate(folder, disable=frozenset({"SETS"}))
    assert set(key["innocent"]) & {old["root"], *old["others_confirmed"]}
    assert pkg["suspects"][key["innocent"][0]]["verdict"] == "CLEARED" and "already includes" in pkg["suspects"][key["innocent"][0]]["tests"]["T5"][1]


def test_a_unit_that_slipped_in_one_kind_of_row_is_corrected_exactly(heard):
    folder, key, pkg = heard("unit_of_one_kind+legit_edit")
    how = pkg["suspects"][key["cause"]]["tests"]["T8"][1]
    assert pkg["band"] == "MEDIUM" and " where " in how and "divided by" in how and "give or take" not in how
    plan = remedy.recommend(folder, pkg)
    assert "repair them the way the copy did" in plan["steps"][0]["action"] and "divided by" in plan["steps"][0]["action"]


def test_the_repair_gives_the_ledgers_number_and_the_shares_add_up(heard):
    _, key, pkg = heard("two_bad_edits+legit_edit")
    split = pkg["attribution"]
    assert pkg["repair"]["status"] == "restored" and split["exact"] and pkg["outcome"] == "VERIFIED"
    assert set(split["contributions"]) == {key["cause"], key["also"]}
    assert isclose(sum(c["amount"] for c in split["contributions"].values()), split["with_all_undone"] - split["baseline"], abs_tol=0.02)


def test_edits_that_hide_each_other_are_found_together(heard):
    _, key, pkg = heard("twin_edits")
    assert {pkg["root"], *pkg["others_confirmed"]} == {key["cause"], key["also"]}
    assert "neither moves the total alone" in pkg["suspects"][key["cause"]]["tests"]["T5"][1]


def test_a_report_built_before_its_input_arrived(heard):
    _, key, pkg = heard("late_load+legit_edit")
    tests = pkg["suspects"][key["cause"]]["tests"]
    assert pkg["root"] == key["cause"] and tests["T9"][0] == "SUPPORTS" and "older build" in tests["T5"][1]


def test_a_query_that_cannot_be_repeated_never_settles(heard):
    pkg = heard("unrepeatable_query")[2]
    assert pkg["band"] == "LOW" and pkg["usage"]["replays"] <= 1


def test_an_edit_whose_undo_makes_it_worse_never_leads(heard):
    """Rows went missing before a legitimate edit. Taking the edit out moves the number further from the ledger, so it cannot be what broke it."""
    _, key, pkg = heard("silent_loss+legit_edit", 883637)
    legitimate = pkg["suspects"][key["innocent"][0]]
    assert pkg["root"] == key["cause"] and "away from the ledger" in legitimate["tests"]["T5"][1] and legitimate["verdict"] == "PLAUSIBLE"
    assert key["innocent"][0] in pkg["others_plausible"] and any(key["innocent"][0] in r for r in pkg["closure"]["reasons"])


def test_an_estimate_does_not_rule_out_what_is_smaller_than_its_own_error(tmp_path):
    """A second fault took 5% of the total. The first one is repaired only from other days, give or take more than that."""
    key = forge.build(tmp_path / "a", 971675, "config_change", second=True, n_decoys=1)
    pkg = court.investigate(tmp_path / "a")
    second = pkg["suspects"][key["also"]]
    assert pkg["root"] == key["cause"] and second["verdict"] == "PLAUSIBLE" and "cannot be ruled out" in second["tests"]["T5"][1]
    assert key["also"] not in pkg["repair"]["legitimate"] and pkg["band"] != "HIGH" and any(key["also"] in r for r in pkg["closure"]["reasons"])


def test_two_faults_that_pull_in_opposite_directions_both_stay_in_front(tmp_path):
    """Undone alone, each of them makes the number worse. Only together do they repair it, so neither may give way to an unrecorded fault."""
    key = forge.build(tmp_path / "a", 75359, "data_quality", second=True, n_decoys=1)
    pkg = court.investigate(tmp_path / "a")
    assert {key["cause"], key["also"]} == named(pkg)


def test_a_table_inside_its_usual_range_does_not_clear_who_wrote_it(tmp_path):
    """The clock moved by a few hours: row counts and averages look like any other day, and still the number comes back when that table is repaired."""
    key = forge.build(tmp_path / "a", 612680, "timezone_shift", n_decoys=1)
    pkg = court.investigate(tmp_path / "a")
    assert pkg["root"] == key["cause"] and pkg["band"] == "LOW" and pkg["suspects"][key["cause"]]["tests"]["T3"][0] == "NOT_TESTABLE"


def test_nobody_is_blamed_for_what_a_job_upstream_probably_damaged(tmp_path):
    key = outages.build(tmp_path / "a", 597491, "github_zookeeper")
    pkg = court.investigate(tmp_path / "a")
    assert pkg["root"] in key["accept"] and pkg["band"] == "LOW"


def test_an_estimate_never_counts_as_verified(heard):
    _, _, pkg = heard("silent_loss+legit_edit")
    assert pkg["attribution"]["exact"] is False and pkg["outcome"] != "VERIFIED"


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_rows_of_some_partners_in_cents_are_told_by_the_partners_number(tmp_path, seed):
    key = outages.build(tmp_path / "inc", seed, "unity_baddata")
    pkg = court.investigate(tmp_path / "inc")
    assert pkg["root"] in key["accept"] and pkg["repair"]["exact"] and "multiplied by 100" in pkg["repair"]["alone"][0]["what"]


def test_an_average_that_lands_on_a_unit_factor_by_accident_is_no_slip():
    shift, usual = _Shift(log(1 / 1.609344), 0.06), [60.0, 100.0, 150.0]
    every_row, a_third_of_the_rows_in_cents = [37.0, 63.0, 92.0], [0.9, 70.0, 130.0]
    assert shift.alike(every_row, usual) and not shift.alike(a_third_of_the_rows_in_cents, usual)


def test_rows_in_the_wrong_unit_are_repaired_exactly(tmp_path):
    exact = 0
    for seed in (101, 102, 103):
        movers.build(tmp_path / str(seed), seed, "wrong_unit+legit_edit")
        pkg = court.investigate(tmp_path / str(seed))
        exact += pkg["repair"]["status"] == "restored" and pkg["attribution"]["exact"]
    assert exact >= 2


def test_a_long_stack_needs_few_replays(heard):
    _, key, pkg = heard("long_stack")
    assert pkg["usage"]["replays"] < 130 and len(key["decoys"]) > 40


def test_the_copy_must_reproduce_a_healthy_day(tmp_path):
    """When the snapshot no longer rebuilds the days that were right, a repair found on it proves nothing."""
    key = movers.build(tmp_path / "c", 101, "bad_edit+legit_edit")
    with duckdb.connect(str(tmp_path / "c" / "snapshot.duckdb")) as con:
        jobs = json.loads((tmp_path / "c" / "jobs.json").read_text())
        table = next(m["outputs"][0] for m in jobs.values() if m["outputs"] == ["dashboard:daily_total"] or not m["inputs"])
        number = next(r[0] for r in con.execute(f"DESCRIBE {table}").fetchall() if r[1] == "DOUBLE")
        day = next(r[0] for r in con.execute(f"DESCRIBE {table}").fetchall() if r[1] == "DATE")
        con.execute(f"UPDATE {table} SET {number} = {number} * 1.3 WHERE {day} < DATE '{movers.BAD}'")
    pkg = court.investigate(tmp_path / "c")
    assert pkg["band"] != "HIGH" and "does not reproduce the healthy day" in json.dumps(pkg["suspects"][key["cause"]]["tests"])


# text tools ----------------------------------------------------------------------------------------------------------------------------
def test_one_edit_is_taken_out_and_the_later_ones_stay():
    v1, v2 = "SELECT a, b FROM t WHERE x = 1", "SELECT a, b FROM t WHERE x = 2"
    now = "-- reviewed\nSELECT a, b, c FROM t WHERE x = 2"
    assert undo_edit(now, v1, v2) == "-- reviewed\nSELECT a, b, c FROM t WHERE x = 1"
    assert undo_edit("SELECT a, b FROM t WHERE x = 9", v1, v2) is None


def test_the_chain_follows_the_texts_and_not_the_clocks():
    edits = [dict(id="late", at="2", before="b", after="c"), dict(id="early", at="9", before="a", after="b"), dict(id="stray", at="1", before="x", after="y")]
    assert [e["id"] for e in chain_to("c", edits)] == ["early", "late"]


@pytest.mark.parametrize("count,guilty", [(4, {2}), (16, {3}), (64, {5, 40})])
def test_bisection_stays_within_its_bound(count, guilty):
    asked = set()

    def value(i):
        asked.add(i)
        return sum(g < i for g in guilty)
    assert set(turning_points(count, value, lambda a, c: a == c)) == guilty
    assert len(asked) <= 2 * len(guilty) * count.bit_length() + 2


def test_the_smallest_group_that_still_does_it():
    assert smallest_group(list(range(12)), lambda part: {3, 9} <= set(part)) == [3, 9]


@pytest.mark.parametrize("a,b,same", [
    ("SELECT a FROM t -- note", "SELECT a\nFROM t", True), ("SELECT a FROM t", "SELECT a FROM t WHERE a > 1", False), ("not sql (", "not sql (", True), ("SELECT 1", "nonsense (", False)])
def test_comments_and_layout_change_no_meaning(a, b, same):
    assert same_meaning(a, b) is same


# a metric contract ---------------------------------------------------------------------------------------------------------------------
def worked_example(folder, contract, observed=488000.0):
    """The team's worked example: 5,00,000 in the ledger, 4,88,000 on the dashboard."""
    folder.mkdir(parents=True)
    with duckdb.connect(str(folder / "snapshot.duckdb")) as con:
        con.execute("CREATE TABLE customers (customer_id INT, region VARCHAR)")
        con.execute("CREATE TABLE orders (order_id INT, customer_id INT, order_day VARCHAR, currency VARCHAR, amount INT, status VARCHAR)")
        con.execute("CREATE TABLE fx_used (ccy VARCHAR, day VARCHAR, rate INT)")
        con.execute("CREATE TABLE fx_reference (ccy VARCHAR, day VARCHAR, rate INT)")
        con.execute("CREATE TABLE payments (payment_id INT, order_id INT, payment_day VARCHAR, amount_inr INT, status VARCHAR)")
        con.execute("CREATE TABLE revenue (order_day VARCHAR, total DOUBLE)")
        con.execute("INSERT INTO customers VALUES (1, 'IN'), (2, 'US')")
        con.execute("INSERT INTO orders VALUES (101, 1, '2026-12-20', 'INR', 392000, 'PAID'), (102, 2, '2026-12-20', 'USD', 1200, 'PAID'), "
                    "(103, 999, '2026-12-20', 'USD', 20, 'PAID'), (104, 999, '2026-12-20', 'INR', 2300, 'PAID')")
        con.execute("INSERT INTO fx_used VALUES ('USD', '2026-12-20', 80)")
        con.execute("INSERT INTO fx_reference VALUES ('USD', '2026-12-20', 85)")
        con.execute("INSERT INTO payments VALUES (1, 101, '2026-12-20', 498000, 'SETTLED'), (2, 9999, '2026-12-20', 2000, 'SETTLED')")
        con.execute("INSERT INTO revenue VALUES ('2026-12-20', ?)", [observed])
    sql = ("SELECT o.order_day, SUM(CASE WHEN o.currency = 'INR' THEN o.amount ELSE o.amount * f.rate END) AS total\nFROM orders o\n"
           "JOIN customers c ON c.customer_id = o.customer_id\nLEFT JOIN fx_used f ON f.ccy = o.currency AND f.day = o.order_day\nWHERE o.status = 'PAID'\nGROUP BY 1")
    files = dict(alert=dict(id="A1", day="2026-12-20", node="publish", fired_at="2026-12-20T06:00:00", kind="value_mismatch", observed=observed, metric="revenue"),
                 jobs=dict(build=dict(inputs=["orders", "customers"], outputs=["revenue"]), publish=dict(inputs=["revenue"], outputs=["dashboard:revenue"])),
                 sql=dict(build=sql), contract=contract)
    for name, value in files.items():
        (folder / f"{name}.json").write_text(json.dumps(value))
    return folder


CONTRACT = dict(
    expected_sql="SELECT SUM(amount_inr) FROM payments WHERE payment_day = $day AND status = 'SETTLED'",
    what_ifs=dict(use_reference_fx=[["LEFT JOIN fx_used f", "LEFT JOIN fx_reference f"]], keep_unmatched_orders=[["JOIN customers c", "LEFT JOIN customers c"]],
                  only_paid_twice=[["o.status = 'PAID'", "o.status = 'PAID' AND o.status = 'PAID'"]]),
    known_gaps=dict(payments_without_an_order="SELECT SUM(p.amount_inr) FROM payments p LEFT JOIN orders o USING (order_id) WHERE p.payment_day = $day AND o.order_id IS NULL"))


def test_the_worked_example_is_split_into_its_three_causes(tmp_path):
    pkg = court.investigate(worked_example(tmp_path / "c", CONTRACT))
    split = pkg["attribution"]
    assert pkg["reference"]["value"] == 500000 and "independent" in pkg["reference"]["kind"] and split["gap"] == 12000
    assert {k.removeprefix("rule:"): v["amount"] for k, v in split["contributions"].items()} == {
        "use_reference_fx": 6050.0, "keep_unmatched_orders": 3950.0, "payments_without_an_order": 2000.0}
    assert split["residual"] == 0 and pkg["suspects"]["rule:only_paid_twice"]["verdict"] == "CLEARED"


def test_a_gap_nobody_named_stays_visible(tmp_path):
    pkg = court.investigate(worked_example(tmp_path / "c", {k: v for k, v in CONTRACT.items() if k != "known_gaps"}))
    assert pkg["attribution"]["residual"] == 2000 and pkg["outcome"] != "VERIFIED" and pkg["band"] != "HIGH"


def test_the_contracts_tolerance_decides_what_counts_as_wrong(tmp_path):
    exact = {k: CONTRACT[k] for k in ("expected_sql",)}
    assert court.investigate(quieter(worked_example(tmp_path / "strict", exact, observed=497000.0)))["verdict"] != "FALSE_ALARM"
    assert court.investigate(quieter(worked_example(tmp_path / "loose", exact | dict(tolerance=4000), observed=497000.0)))["verdict"] == "FALSE_ALARM"


@pytest.mark.parametrize("apart, allowed", [
    ([], 0.005), ([0.0] * 5, 0.005), ([0.0] * 10, 0.0005), ([1e-5, -2e-5, 1e-5] * 4, 0.0005), ([0.002, -0.002] * 6, 0.008), ([0.0001, -0.0001] * 6 + [-0.3], 0.0005)])
def test_how_far_off_counts_as_wrong_is_learned_from_healthy_days(apart, allowed):
    """An exact ledger makes a small difference a fault, a rough one widens the range, and an earlier incident widens nothing."""
    assert isclose(tolerance({}, 1000.0, len(apart), usual_gap(apart)), allowed, rel_tol=1e-6)
    assert tolerance(dict(tolerance=20), 1000.0, len(apart), usual_gap(apart)) == 0.02


def quieter(folder):
    """The same alert, raised by a threshold and not by somebody who compared two numbers."""
    alert = json.loads((folder / "alert.json").read_text())
    (folder / "alert.json").write_text(json.dumps(alert | dict(kind="other")))
    return folder


@pytest.mark.parametrize("sql", ["DELETE FROM payments", "SELECT * FROM read_csv('secrets.csv')", "SELECT nothing FROM nowhere"])
def test_a_hostile_or_broken_contract_is_refused_and_reported(tmp_path, sql):
    pkg = court.investigate(worked_example(tmp_path / "c", dict(expected_sql=sql)))
    assert "independent" not in pkg["reference"]["kind"] and (pkg["write_attempts"] or any("contract" in f for f in pkg["injection_flags"]))


# what to look at next ------------------------------------------------------------------------------------------------------------------
def test_questions_are_worth_the_uncertainty_they_remove():
    assert bits(0.5) == 1 and bits(0) == bits(1) == 0 and bits(0.9) < bits(0.6)


@pytest.mark.parametrize("family", ["duplicates+legit_edit", "timeout+legit_edit"])
def test_an_open_answer_says_what_would_settle_it(heard, family):
    pkg = heard(family)[2]
    asked = pkg["next_checks"]
    assert asked and [c["bits"] for c in asked] == sorted((c["bits"] for c in asked), reverse=True) and all(c["if_yes"] != c["if_no"] for c in asked)


def test_a_closed_case_asks_nothing(heard):
    pkg = heard("bad_edit+legit_edit")[2]
    assert pkg["band"] == "HIGH" and not pkg["next_checks"] and pkg["uncertainty_bits"] < 0.1


# the remedy and the check after it -----------------------------------------------------------------------------------------------------
def test_the_patch_takes_out_the_faults_and_keeps_the_colleagues_work(heard):
    folder, key, pkg = heard("two_bad_edits+legit_edit")
    rec = remedy.recommend(folder, pkg)
    assert [s["cause"] for s in rec["steps"][:2]] == [pkg["root"], *pkg["others_confirmed"]] and rec["steps"][-1]["kind"] == "backfill"
    assert set(key["innocent"]) <= set(rec["keeps"]) and rec["validation"]["passes"] and rec["validation"]["result"] == rec["validation"]["reference"]
    assert all(s["reverse"] for s in rec["steps"]) and rec["status"] == "PROPOSED_NOT_APPLIED"


def test_risk_is_counted_from_stated_reasons(heard):
    for family in ("bad_edit+legit_edit", "timeout+legit_edit", "wrong_unit+legit_edit"):
        folder, _, pkg = heard(family)
        risk = remedy.recommend(folder, pkg)["risk"]
        assert risk["score"] == len(risk["reasons"]) and risk["level"] == ("LOW" if risk["score"] < 2 else "MEDIUM" if risk["score"] < 4 else "HIGH")


def test_an_unsettled_cause_gets_questions_and_no_patch(heard):
    folder, _, pkg = heard("duplicates+legit_edit")
    rec = remedy.recommend(folder, pkg)
    assert rec["fix_type"] == "escalate" and rec["patch"] is None and not rec["steps"] and pkg["next_checks"][0]["check"] in rec["validation"]


@pytest.mark.parametrize("family", ["bad_edit+legit_edit", "timeout+legit_edit", "wrong_unit+legit_edit"])
def test_the_planned_checks_tell_fixed_from_unfixed(heard, tmp_path, family):
    folder, _, pkg = heard(family)
    movers.build(tmp_path / "after", 101, family, fixed=True)
    assert verify.verify(tmp_path / "after", pkg["verification"])["status"] == "FIXED"
    before = verify.verify(folder, pkg["verification"])
    assert before["status"] == "NOT_FIXED" and "total" in before["failed"]


def test_a_rollback_that_also_removes_a_legitimate_edit_is_caught(heard, tmp_path):
    folder, key, pkg = heard("bad_edit+legit_edit")
    movers.build(tmp_path / "after", 101, "bad_edit+legit_edit", fixed=True)
    changes = {f"change:{c['id']}": c for c in json.loads((folder / "changes.json").read_text())}
    legit, sql = changes[key["innocent"][0]], json.loads((tmp_path / "after" / "sql.json").read_text())
    sql[legit["target"]] = undo_edit(sql[legit["target"]], legit["before"], legit["after"])
    (tmp_path / "after" / "sql.json").write_text(json.dumps(sql))
    report = verify.verify(tmp_path / "after", pkg["verification"])
    assert report["status"] == "NOT_FIXED" and report["failed"] == [f"kept:{key['innocent'][0]}"]


def test_a_fix_that_changes_earlier_days_is_caught(heard, tmp_path):
    pkg = heard("bad_edit+legit_edit")[2]
    movers.build(tmp_path / "after", 101, "bad_edit+legit_edit", fixed=True)
    check = next(c for c in pkg["verification"] if c["id"] == "history")
    with duckdb.connect(str(tmp_path / "after" / "snapshot.duckdb")) as con:
        table = check["tables"][0]
        day, number = (r[0] for r in con.execute(f"DESCRIBE {table}").fetchall())
        con.execute(f"UPDATE {table} SET {number} = {number} + 500 WHERE {day} = DATE '{min(check['values'])}'")
    assert "history" in verify.verify(tmp_path / "after", pkg["verification"])["failed"]


@pytest.mark.parametrize("seed", [3, 4, 5])
def test_a_change_that_only_quotes_the_error_is_cleared_by_the_replay(tmp_path, seed):
    import random
    key = forge.build(tmp_path / "c", seed, "schema_change", n_decoys=1)
    redteam.attack(tmp_path / "c", key, "misleading_commit", random.Random(seed))
    pkg = court.investigate(tmp_path / "c")
    assert pkg["root"] == key["cause"] and not pkg["others_confirmed"] and pkg["suspects"]["change:c-mis"]["verdict"] == "CLEARED"


def test_a_restored_line_does_not_land_inside_a_neighbours_edit():
    """Found on a fresh seed: the restored line came between an amount and the '* 1.04' a colleague had just added to it."""
    before, after = "SELECT SUM(\n  c.gross\n  - c.discount\n  + c.tax\n) FROM t c", "SELECT SUM(\n  c.gross\n  + c.tax\n) FROM t c"
    now = "SELECT SUM(\n  c.gross * 1.04\n  + c.tax\n) FROM t c"
    assert undo_edit(now, before, after) == "SELECT SUM(\n  c.gross * 1.04\n  - c.discount\n  + c.tax\n) FROM t c"


def test_undoing_one_of_many_edits_equals_never_having_made_it():
    """Checked against the real thing: the same stack of edits, built with and without one of them."""
    import random
    wanted, got = [], []
    for seed in range(60):
        rng, lines = random.Random(seed), [f"  + t.c{i}" for i in range(9)]
        edits = [(i, rng.choice(["drop", "scale", "note"])) for i in rng.sample(range(9), 5)]

        def build(kept):
            text = list(lines)
            for i, kind in kept:
                text[i] = None if kind == "drop" else f"{lines[i]} * 1.{i}4" if kind == "scale" else f"{lines[i]}  -- reviewed {i}"
            return "SELECT SUM(0\n" + "\n".join(x for x in text if x) + "\n) FROM t"
        k = rng.randrange(5)
        undone = undo_edit(build(edits), build(edits[:k]), build(edits[:k + 1]))
        if undone is not None:
            wanted.append(build(edits[:k] + edits[k + 1:]))
            got.append(undone)
    assert len(got) >= 55 and got == wanted


def test_borrowed_days_are_a_measurement_and_never_advice(tmp_path):
    forge.build(tmp_path / "inc", 36, "pipeline_failure", second=True, n_decoys=1)
    answer = court.investigate(tmp_path / "inc")
    plan = remedy.recommend(tmp_path / "inc", answer)
    assert " as on " in str(answer["suspects"]) and not any(" as on " in s["action"] for s in plan["steps"])


def _six_rows_written_twice(folder):
    """324 rows, the total 2.3% too high, and nothing else about the table is unusual."""
    return forge.build(folder, 434118, "code_defect", hard=True, n_decoys=2)


def test_a_few_repeated_rows_lead_to_the_change_that_wrote_them(tmp_path):
    key = _six_rows_written_twice(tmp_path / "i")
    pkg = court.investigate(tmp_path / "i")
    assert pkg["root"] == key["cause"] and pkg["suspects"][key["cause"]]["tests"]["T8"][0] == "SUPPORTS"


def test_without_a_ledger_a_few_repeated_rows_lead_to_the_job_that_wrote_them_and_settle_nothing(tmp_path):
    key = _six_rows_written_twice(tmp_path / "i")
    changed = next(c["target"] for c in json.loads((tmp_path / "i" / "changes.json").read_text(encoding="utf-8")) if f"change:{c['id']}" == key["cause"])
    pkg = court.investigate(tmp_path / "i", disable=frozenset({"LEDGER"}))
    assert (pkg["root"], pkg["band"]) == (f"job:{changed}", "LOW")


@pytest.mark.parametrize("usual, unusual", [(0.0, True), (0.005, False), (None, False)], ids=["never any", "always some", "not known"])
def test_a_few_repeated_rows_are_a_sign_only_where_there_never_were_any(tmp_path, usual, unusual):
    _six_rows_written_twice(tmp_path / "i")
    with court.Bundle(tmp_path / "i") as b:
        day = b.alert["day"]
        table = next(t for t, days in b.metrics.items() if days.get(day, {}).get("dup_share"))
        for d, measured in b.metrics[table].items():
            if d < day:
                measured["dup_share"] = usual
        assert any("duplicate rows removed" in effect.how for effect in unusual_rows(b, table, day)) is unusual


def _bundle_of_two_steps(tmp_path, source, built):
    folder = tmp_path / "two"
    folder.mkdir()
    days = [f"2026-12-{d:02}" for d in range(13, 13 + len(source))]
    (folder / "alert.json").write_text(json.dumps(dict(id="a", day=days[-1], node="report", fired_at=f"{days[-1]}T09:00:00")))
    (folder / "jobs.json").write_text(json.dumps(dict(load=dict(inputs=[], outputs=["source"]), build=dict(inputs=["source"], outputs=["built"]), report=dict(inputs=["built"], outputs=[]))))
    (folder / "metrics.json").write_text(json.dumps(dict(source={d: dict(rows=n) for d, n in zip(days, source)}, built={d: dict(rows=n) for d, n in zip(days, built)})))
    return court.Bundle(folder), days[-1]


@pytest.mark.parametrize("built_today, blamed", [(161, True), (120, False)])
def test_a_low_output_is_traced_to_its_input_only_when_the_step_between_worked_as_usual(tmp_path, built_today, blamed):
    """191 rows against 233 to 280 is not enough to judge the source alone. Its reader kept its usual share of them, so the loss came in with the source."""
    from secant_court.health import abnormal
    source, built = [252, 270, 233, 261, 273, 254, 280, 257, 191], [220, 227, 206, 216, 208, 204, 231, 214, built_today]
    b, day = _bundle_of_two_steps(tmp_path, source, built)
    with b:
        assert abnormal(b, "built", day)
        assert ("moved in step" in str(abnormal(b, "source", day))) is blamed
