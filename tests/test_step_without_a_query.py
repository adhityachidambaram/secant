"""Overdrive gap 1: a step that can't be run again never clears the change before it, a link that a query shows is read, a sample is no experiment."""
import json

import duckdb
import pytest

from secant_court.court import investigate
from secant_court.sqlguard import inspect

DAYS = [f"2026-12-{d:02d}" for d in range(10, 22)]
TODAY = DAYS[-1]
CLEAN = "SELECT day, id, shop, amount FROM sales WHERE shop <> 'closed'"


def folder(path, middle_has_query=True, linked=True):
    path.mkdir()
    con = duckdb.connect(str(path / "snapshot.duckdb"))
    con.execute("CREATE TABLE sales (day DATE, id INTEGER, shop VARCHAR, amount DOUBLE)")
    for t in ("clean", "priced"):
        con.execute(f"CREATE TABLE {t} (day DATE, id INTEGER, shop VARCHAR, amount DOUBLE)")
    con.execute("CREATE TABLE income (day DATE, total DOUBLE)")
    faulty, ledger = CLEAN + " AND shop <> 'b'", {}
    for k, d in enumerate(DAYS):
        con.executemany("INSERT INTO sales VALUES (?, ?, ?, ?)", [(d, i, "abcde"[i % 5], 20 + (i * 13 + k * 17) % 60) for i in range(60 + k % 4)])
        con.execute(f"INSERT INTO clean SELECT * FROM ({faulty if d == TODAY else CLEAN}) WHERE day = '{d}'")
        con.execute(f"INSERT INTO priced SELECT day, id, shop, amount * 1.1 FROM clean WHERE day = '{d}'")
        con.execute(f"INSERT INTO income SELECT day, SUM(amount) FROM priced WHERE day = '{d}' GROUP BY day")
        ledger[d] = con.execute(f"SELECT SUM(amount) * 1.1 FROM sales WHERE day = '{d}'").fetchone()[0]
    shown = con.execute(f"SELECT total FROM income WHERE day = '{TODAY}'").fetchone()[0]
    con.close()
    jobs = {"load": dict(inputs=[], outputs=["sales"]), "tidy": dict(inputs=["sales"], outputs=["clean"]), "price": dict(inputs=["clean"] if linked else [], outputs=["priced"]),
            "sum_up": dict(inputs=["priced"], outputs=["income"]), "page": dict(inputs=["income"], outputs=[])}
    sql = {"tidy": faulty, "price": "SELECT day, id, shop, amount * 1.1 AS amount FROM clean", "sum_up": "SELECT day, SUM(amount) AS total FROM priced GROUP BY day"}
    if not middle_has_query:
        sql.pop("price")
    files = dict(alert=dict(id="A", day=TODAY, node="page", fired_at=f"{TODAY}T06:00:00", kind="value_mismatch", observed=shown, expected=ledger[TODAY]), jobs=jobs, ledger=ledger, sql=sql, past_incidents=[],
                 changes=[dict(id="c1", at="2026-12-20T15:00:00", kind="sql", target="tidy", summary="Tidy the shops", before=CLEAN, after=faulty)],
                 metrics={t: {d: dict(rows=n) for d in DAYS} for t, n in (("sales", 60), ("clean", 60), ("priced", 60), ("income", 1))},
                 runs=[dict(job=j, day=d, status="SUCCESS", start=f"{d}T0{h}:00:00") for d in DAYS for h, j in enumerate(jobs, 1)])
    for name, value in files.items():
        (path / f"{name}.json").write_text(json.dumps(value))
    (path / "logs.jsonl").write_text(json.dumps(dict(ts=f"{TODAY}T02:00:00", node="load", level="INFO", msg="done")))


def test_a_step_without_a_query_makes_the_test_void_and_clears_nobody(tmp_path):
    folder(tmp_path / "in", middle_has_query=False)
    found = investigate(tmp_path / "in")
    change = found["suspects"]["change:c1"]
    assert change["verdict"] != "CLEARED" and "price" in change["tests"]["T5"][1] and "no stored query" in change["tests"]["T5"][1]
    assert found["root"] == "change:c1" and found["band"] == "LOW"


def test_a_link_that_only_the_query_shows_is_read(tmp_path):
    folder(tmp_path / "in", linked=False)
    found = investigate(tmp_path / "in")
    assert found["root"] == "change:c1" and found["band"] == "HIGH" and found["repair"]["basis"] == "reproduced"
    assert any("doesn't say that price reads clean" in f for f in found["injection_flags"])


@pytest.mark.parametrize("query", ["SELECT * FROM t USING SAMPLE 10%", "SELECT * FROM t TABLESAMPLE reservoir(5)"])
def test_a_sample_is_no_repeatable_query(query):
    assert inspect(query).verdict == "unrepeatable"


def test_a_plain_query_stays_repeatable():
    assert inspect("SELECT * FROM t LIMIT 5").verdict == "replayable"
