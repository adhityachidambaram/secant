"""A real project: a Git repository, a warehouse, a run list, logs and a ledger. Built by demo/shop.py, read by ingest/."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import duckdb
import pytest

from bench.scenarios import company
from demo.shop import Shop
from ingest import records, warehouse
from ingest.__main__ import check, main
from ingest.export import export
from ingest.git_history import Git, commits
from ingest.project import load_project
from ingest.sql_files import plain_sql
from secant_court import court, remedy, verify
from secant_court.trend import creep


@pytest.fixture(scope="session")
def quiet_shop(tmp_path_factory):
    shop = Shop(tmp_path_factory.mktemp("shop") / "base")
    shop.create(seed=7)
    return shop


@pytest.fixture
def shop(quiet_shop, tmp_path):
    shutil.copytree(quiet_shop.folder, tmp_path / "shop")
    return Shop(tmp_path / "shop")


def _last_commit(shop: Shop) -> str:
    return "change:" + shop.git("log", "-1", "--format=%H").strip()[:10]


def _take_the_ledger_away(shop: Shop) -> None:
    settings = shop.folder / "secant.yaml"
    settings.write_text(re.sub(r"(?m)^ledger: .*\n", "", settings.read_text(encoding="utf-8")), encoding="utf-8")


def _fingerprint(folder: Path) -> dict[str, str]:
    return {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.rglob("*")) if p.is_file()}


def test_a_quiet_day_raises_nothing(quiet_shop, tmp_path, capsys):
    assert main(["check", "--project", str(quiet_shop.folder), "--out", str(tmp_path)]) == 0
    assert "nothing unusual" in capsys.readouterr().out


def test_a_very_large_table_costs_days_and_not_the_proof(shop, tmp_path, monkeypatch):
    monkeypatch.setattr(warehouse, "MOST_ROWS", 2000)
    shop.spoil("discount")
    shop.night()
    folder, _, _ = check(shop.folder, tmp_path / "evidence")
    with duckdb.connect(str(folder / "snapshot.duckdb"), read_only=True) as con:
        rows, days = con.execute("SELECT COUNT(*), COUNT(DISTINCT CAST(created_at AS DATE)) FROM raw_shipments").fetchone()
    assert rows <= 2000 and days == 4
    assert any("only 3 days" in p for p in json.loads((folder / "source.json").read_text(encoding="utf-8"))["not_available"])
    answer = court.investigate(folder)
    assert (answer["root"], answer["verdict"], answer["band"]) == (_last_commit(shop), "ROOT_CAUSE", "HIGH")


@pytest.mark.parametrize("case, cause", [("discount", "commit"), ("cancelled", "commit"), ("fuel", "commit"), ("crash", "commit"), ("renamed", "commit"), ("peak_and_discount", "commit"),
                                         ("duplicates", "job:load_shipments"), ("cents", "job:load_shipments")])
def test_the_cause_is_found_in_a_real_repository(shop, tmp_path, case, cause):
    shop.spoil(case)
    shop.night()
    folder, found, alert = check(shop.folder, tmp_path / "out")
    assert found and alert
    answer = court.investigate(folder)
    assert (answer["root"], answer["band"] != "LOW") == (_last_commit(shop) if cause == "commit" else cause, True)


def test_without_a_ledger_the_fix_is_held_against_what_the_copy_showed(shop, tmp_path):
    _take_the_ledger_away(shop)
    shop.spoil("discount")
    shop.night()
    before = check(shop.folder, tmp_path / "before")[0]
    answer = court.investigate(before)
    total, plan = answer["verification"][0], remedy.recommend(before, answer)
    assert not answer["reference"]["kind"].startswith("independent") and answer["band"] == "LOW"
    assert any("nothing says which of the two numbers is right" in c["why"] for c in answer["confidence_caps"])
    assert answer["root"] == _last_commit(shop) and "the copy gave" in total["what"] and total["value"] == plan["validation"]["result"] and "no ledger" in plan["validation"]["why"]
    assert verify.verify(before, answer["verification"])["status"] == "NOT_FIXED"
    shop.fix()
    assert verify.verify(check(shop.folder, tmp_path / "after")[0], answer["verification"])["status"] == "FIXED"


def test_without_a_ledger_filling_a_missing_table_from_other_days_explains_nothing(shop, tmp_path):
    """Borrowing the missing rows from earlier days always makes a report. Only the undo of the commit says why there was none."""
    _take_the_ledger_away(shop)
    shop.spoil("crash")
    shop.night()
    before = check(shop.folder, tmp_path / "before")[0]
    answer, asked = court.investigate(before), " ".join(c["check"] for c in court.investigate(before)["next_checks"])
    assert answer["causes"] == answer["repair"]["members"] == [_last_commit(shop)] and answer["repair"]["status"] == "restored" and answer["band"] == "MEDIUM"
    assert "already include" not in asked and "How many rows" not in asked, "nobody is asked whether a change that stopped the report was legitimate"
    shop.fix()
    assert verify.verify(check(shop.folder, tmp_path / "after")[0], answer["verification"])["status"] == "FIXED"


def test_a_change_that_stops_the_build_is_proven_on_the_copy_without_a_ledger(shop, tmp_path):
    _take_the_ledger_away(shop)
    shop.spoil("crash")
    shop.night()
    answer = court.investigate(check(shop.folder, tmp_path / "out")[0])
    outcome, why = answer["suspects"][_last_commit(shop)]["tests"]["T5"]
    assert (answer["root"], answer["verdict"], answer["band"]) == (_last_commit(shop), "ROOT_CAUSE", "MEDIUM")
    assert outcome == "SUPPORTS" and "fails on the copy as it did on the platform" in why


def test_two_faults_on_one_day_are_both_named(shop, tmp_path):
    shop.spoil("two")
    shop.night()
    answer = court.investigate(check(shop.folder, tmp_path / "out")[0])
    assert answer["root"] == _last_commit(shop) and "job:load_shipments" in [*answer["others_confirmed"], *answer["others_plausible"]]
    assert answer["repair"]["status"] == "restored" and set(answer["repair"]["members"]) == {_last_commit(shop), "raw_shipments"}
    plan = remedy.recommend(next((tmp_path / "out").iterdir()), answer)
    assert [s["cause"] for s in plan["steps"]] == [_last_commit(shop), "job:load_shipments", _last_commit(shop)] and "duplicate rows removed" in plan["steps"][1]["action"]
    assert plan["validation"]["passes"] and plan["validation"]["gap_closed_pct"] >= 99 and not any("still open" in r for r in plan["risk"]["reasons"])
    assert any(c["id"] == "tables" and "raw_shipments" in c["tables"] for c in answer["verification"])


def test_a_tenth_of_a_percent_is_an_incident_where_the_books_always_agreed(tmp_path):
    """Parcels moved across midnight. Most of what left the day came back from the day before, so the total is almost right."""
    key = company.build(tmp_path / "case", 938460, "day_shift")
    alert, pkg = json.loads((tmp_path / "case" / "alert.json").read_text(encoding="utf-8")), court.investigate(tmp_path / "case")
    assert alert["kind"] == "value_mismatch" and 0.001 < abs(alert["observed"] / alert["expected"] - 1) < 0.005
    assert (pkg["verdict"], pkg["root"], pkg["repair"]["exact"]) == ("ROOT_CAUSE", key["cause"], True) and "0.13%" in pkg["severity"]["reason"]


def test_an_unrepaired_day_last_week_does_not_hide_a_new_fault(shop, tmp_path):
    ledger = shop.folder / "state" / "ledger.csv"
    lines = ledger.read_text(encoding="utf-8").splitlines()
    day, amount = lines[-6].split(",")
    lines[-6] = f"{day},{float(amount) * 1.4:.2f}"
    ledger.write_text("\n".join(lines) + "\n", encoding="utf-8")
    shop.spoil("fuel")
    shop.night()
    folder, _, alert = check(shop.folder, tmp_path / "out")
    assert alert["kind"] == "value_mismatch" and court.investigate(folder)["root"] == _last_commit(shop)


def test_a_price_change_that_finance_applied_too_is_no_incident(shop, tmp_path):
    shop.spoil("peak")
    shop.night()
    _, found, alert = check(shop.folder, tmp_path / "out")
    assert alert is None and found == []


def test_an_edit_made_by_hand_is_found(shop, tmp_path):
    """What a judge does in the demo: change any model, commit, run the night."""
    file = shop.folder / "models" / "shipment_charges.sql"
    file.write_text(file.read_text(encoding="utf-8").replace("JOIN raw_fuel f ON f.lane = s.lane", "JOIN raw_fuel f ON f.lane = s.lane AND f.lane <> 'west'"), encoding="utf-8")
    shop.git("commit", "-qam", "Skip a lane without a contract", at=shop.moment(16))
    shop.night()
    answer = court.investigate(check(shop.folder, tmp_path / "out")[0])
    assert (answer["root"], answer["band"]) == (_last_commit(shop), "HIGH")


def test_the_project_is_only_read(shop, tmp_path):
    shop.spoil("discount")
    shop.night()
    before = _fingerprint(shop.folder)
    check(shop.folder, tmp_path / "out")
    assert _fingerprint(shop.folder) == before


def test_personal_columns_no_query_uses_stay_in_the_warehouse(quiet_shop, tmp_path):
    folder = export(load_project(quiet_shop.folder), tmp_path / "e")
    with duckdb.connect(str(folder / "snapshot.duckdb"), read_only=True) as con:
        held = {r[0] for r in con.execute("SELECT column_name FROM duckdb_columns() WHERE NOT internal").fetchall()}
    assert held.isdisjoint({"contact_email", "name"}) and {"discount", "country"} <= held
    assert json.loads((folder / "source.json").read_text())["text_columns_left_out"] == {"raw_customers": ["name"], "raw_shipments": ["contact_email"]}


def test_a_secret_in_a_commit_never_reaches_the_evidence_folder(shop, tmp_path):
    shop.write("config/pipeline.yaml", "retries: 2\napi_key: sk-live-4f9a8b7c6d5e4f3a2b1c0d9e8f7a\n")
    shop.git("commit", "-qam", "Use key sk-live-4f9a8b7c6d5e4f3a2b1c0d9e8f7a for the carrier", at=shop.moment(12))
    shop.night()
    folder = export(load_project(shop.folder), tmp_path / "e")
    assert all(b"4f9a8b7c6d5e" not in p.read_bytes() for p in folder.iterdir())


def test_documents_and_tests_are_no_suspects(shop, tmp_path):
    shop.write("docs/notes.md", "revenue\n")
    shop.git("add", "."); shop.git("commit", "-qm", "Notes on daily_revenue", at=shop.moment(12))
    shop.night()
    assert not any("notes" in c["file"] for c in json.loads((export(load_project(shop.folder), tmp_path / "e") / "changes.json").read_text()))


@pytest.mark.parametrize("edit, words", [(lambda t: t + "colour: red\n", "colour"), (lambda t: t.replace("models: models", "models: ../other"), "inside the repository"),
                                         (lambda t: t.replace("warehouse.duckdb", "missing.duckdb"), "does not exist"), (lambda t: "a: [", "not valid YAML"),
                                         (lambda t: t.replace("name: parcel-shop", "name: ../../x"), "name")])
def test_a_wrong_project_file_is_refused_in_words(shop, tmp_path, capsys, edit, words):
    file = shop.folder / "secant.yaml"
    file.write_text(edit(file.read_text(encoding="utf-8")), encoding="utf-8")
    assert main(["check", "--project", str(file), "--out", str(tmp_path / "o")]) == 2
    assert words in capsys.readouterr().err


def test_git_runs_no_command_that_writes_and_no_hook_of_the_repository(shop, tmp_path):
    git, trap = Git(shop.folder), tmp_path / "ran"
    for args in (["commit", "-m", "x"], ["push"], ["config", "a.b", "c"], ["log", "--output=x"], ["log", "--ext-diff"], []):
        with pytest.raises(PermissionError):
            git.run(*args)
    assert len(git.refused) == 6
    script = f'"{Path(shutil.which("git")).as_posix()}" --version > "{trap.as_posix()}"; echo'
    subprocess.run(["git", "-C", str(shop.folder), "config", "core.fsmonitor", script], check=True)
    subprocess.run(["git", "-C", str(shop.folder), "config", "diff.external", script], check=True)
    assert commits(git, "2026-12-01", "2026-12-31") and not trap.exists()


def test_a_merge_counts_when_it_lands(tmp_path):
    shop = Shop(tmp_path / "r")
    shop.folder.mkdir()
    shop.git("init", "-q", "-b", "main")
    shop.write("models/a.sql", "SELECT 1 AS x\n")
    at = lambda day: __import__("datetime").datetime(2026, 12, day, 10)
    shop.git("add", "."); shop.git("commit", "-qm", "start", at=at(1))
    shop.git("checkout", "-qb", "work"); shop.write("models/a.sql", "SELECT 2 AS x\n"); shop.git("commit", "-qam", "edit on a branch", at=at(3))
    shop.git("checkout", "-q", "main"); shop.git("merge", "-q", "--no-ff", "-m", "merge the edit", "work", at=at(9))
    landed = commits(Git(shop.folder), "2026-12-02", "2026-12-20")
    assert [(c.summary, c.at[:10], c.files) for c in landed] == [("merge the edit", "2026-12-09", [("models/a.sql", "SELECT 1 AS x\n", "SELECT 2 AS x\n")])]


def test_dbt_references_become_table_names():
    text = "{{ config(materialized='table') }}\nSELECT * FROM {{ ref('orders') }} o JOIN {{ source('raw', 'fx') }} f USING (day)\n{% if is_incremental() %} WHERE day > 1 {% endif %}"
    assert plain_sql(text).split() == "SELECT * FROM orders o JOIN fx f USING (day)".split()
    assert "{{" in plain_sql("SELECT {{ cents_to_units('x') }} FROM t"), "an unknown macro stays, so the engine can say that it cannot replay the query"


def test_records_in_other_formats_and_clocks(shop, tmp_path):
    (tmp_path / "runs.csv").write_text("job,day,status,start,error\na,2026-12-20,failed,2026-12-20T20:30:00Z,boom\n,2026-12-20,ok,,\n")
    (tmp_path / "x.log").write_text("2026-12-21 02:00:01 WARNING load_a: slow\nnot a log line\n2026-12-21T02:00:02+05:30 [ERROR] [b] gone\n")
    project = load_project(shop.folder).model_copy(update=dict(runs=tmp_path / "runs.csv", logs=[tmp_path / "x.log"]))
    problems: list[str] = []
    assert records.runs(project, "2026-12-10", "2026-12-20", problems)[0]["start"] == "2026-12-21T02:00:00"
    assert [(e["node"], e["level"]) for e in records.logs(project, "2026-12-10", "2026-12-21", "2026-12-22", problems)] == [("load_a", "WARN"), ("b", "ERROR")]
    assert len(problems) == 2


def test_the_key_may_be_any_column_and_a_day_may_be_a_timestamp(tmp_path):
    with duckdb.connect(str(tmp_path / "w.duckdb")) as con:
        con.execute("CREATE TABLE t AS SELECT 'x' AS tag, TIMESTAMP '2026-12-01 08:00:00' + INTERVAL (d) DAY + INTERVAL (i) MINUTE AS seen, i + 100 * d AS code, 1.5 * i AS amount FROM range(6) a(d), range(20) b(i)")
        con.execute("INSERT INTO t SELECT * FROM t WHERE seen >= '2026-12-06' LIMIT 4")
    done = warehouse.copy(tmp_path / "w.duckdb", tmp_path / "s.duckdb", ["t"], "2026-12-06", 14, None, {})
    assert done.metrics["t"]["2026-12-06"]["dup_share"] == round(4 / 24, 4) and done.metrics["t"]["2026-12-05"]["dup_share"] == 0
    folder = tmp_path / "e"
    folder.mkdir()
    shutil.move(tmp_path / "s.duckdb", folder / "snapshot.duckdb")
    (folder / "alert.json").write_text(json.dumps(dict(id="a", day="2026-12-06", node="r", fired_at="2026-12-06T10:00:00")))
    with court.Bundle(folder) as b:
        assert (b.day_column("t", "2026-12-06"), b.key_columns("t", "2026-12-06")) == ("seen", ["code"])


def test_a_slow_drift_is_seen_and_a_flat_gap_is_not():
    import random
    from datetime import date, timedelta
    rng, days = random.Random(5), [str(date(2026, 9, 1) + timedelta(i)) for i in range(60)]
    flat = {d: 1 + rng.gauss(0, 0.002) for d in days}
    drifting = {d: v * (1 + 0.002 * max(0, i - 49)) for i, (d, v) in enumerate(flat.items())}
    assert all(creep(flat, d, may_grow=False) is None for d in days[35:])
    seen = next(d for d in days[50:] if creep(drifting, d, may_grow=False))
    assert days.index(seen) - 49 <= 10
