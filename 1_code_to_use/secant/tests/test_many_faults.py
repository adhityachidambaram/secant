"""Overdrive gaps 2 and 3: more than three faults on one day, and faults that show only together. Every one is named, or the answer says what is still open."""
import json
from random import Random

import duckdb
import pytest

from secant_court.court import investigate

DAYS = [f"2026-12-{d:02d}" for d in range(10, 22)]
TODAY = DAYS[-1]
BILL = """SELECT day, id, shop, kind,
  LEAST(qty, 40) * price AS gross,
  ship AS ship,
  COALESCE(fee, 0) AS fee,
  qty * 0.5 AS packing
FROM sales
WHERE state <> 'test'
  AND kind <> 'gift'
  AND price > 0"""
SUM = """SELECT day,
  SUM(gross) AS goods,
  SUM(ship) AS ships,
  SUM(gross + ship - fee + packing) AS total
FROM bill
WHERE shop <> 'staff'
GROUP BY day"""
EDITS = {"cap": ("bill", "LEAST(qty, 40) * price", "qty * price"), "ship": ("bill", "ship AS ship", "0 AS ship"), "fee": ("bill", "COALESCE(fee, 0) AS fee", "COALESCE(fee, 9) AS fee"),
         "packing": ("bill", "qty * 0.5 AS packing", "qty * 0.05 AS packing"), "test": ("bill", "WHERE state <> 'test'", "WHERE state <> 'tests'"),
         "gift": ("bill", "\n  AND kind <> 'gift'", ""), "staff": ("sum", "\nWHERE shop <> 'staff'", ""),
         "guard": ("sum", "WHERE shop <> 'staff'", "WHERE shop <> 'staff' AND shop <> 'c'"), "again": ("bill", "AND price > 0", "AND price > 0 AND shop <> 'c'"),
         "agreed": ("sum", "gross + ship", "gross * 1.031 + ship"), "layout": ("sum", "SUM(gross) AS goods", "SUM( gross ) AS goods")}


def folder(path, guilty, agreed=(), quiet=("layout",), off=0.0):
    path.mkdir()
    con, rng = duckdb.connect(str(path / "snapshot.duckdb")), Random(5)
    con.execute("CREATE TABLE sales (day DATE, id INTEGER, shop VARCHAR, kind VARCHAR, state VARCHAR, qty INTEGER, price DOUBLE, ship DOUBLE, fee DOUBLE)")
    for d in DAYS:
        con.executemany("INSERT INTO sales VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        [(d, i, rng.choice(["a", "b", "c", "d", "staff"]), rng.choice(["sale", "sale", "sale", "gift"]), "test" if i % 11 == 0 else "paid", 90 if i % 17 == 0 else rng.randint(1, 30),
                          round(rng.uniform(2, 20), 2), round(rng.uniform(1, 6), 2), None if i % 7 == 0 else 1.5) for i in range(150)])
    healthy, now, right, changes = {"bill": BILL, "sum": SUM}, {"bill": BILL, "sum": SUM}, {"bill": BILL, "sum": SUM}, []
    for i, name in enumerate(sorted([*guilty, *agreed, *quiet], key=lambda n: Random(n).random())):
        step, old, new = EDITS[name]
        assert old in now[step]
        after = now[step].replace(old, new)
        changes.append(dict(id=name, at=f"2026-12-20T{10 + i // 6}:{i % 6}0:00", kind="sql", target=step, summary=f"Change number {i}", before=now[step], after=after))
        now[step] = after
        if name not in guilty:
            right[step] = right[step].replace(old, new)
    total = lambda sql, d: con.execute(f"WITH bill AS ({sql['bill']}) SELECT total FROM ({sql['sum']}) WHERE day = '{d}'").fetchone()[0]
    ledger = {d: total(right if d == TODAY else healthy, d) for d in DAYS}
    ledger[TODAY] *= 1 + off
    shown = total(now, TODAY)
    for d in DAYS:
        use, make = now if d == TODAY else healthy, "INSERT INTO {} {}" if d != DAYS[0] else "CREATE TABLE {} AS {}"
        con.execute(make.format("bill", f"SELECT * FROM ({use['bill']}) WHERE day = '{d}'"))
        con.execute(make.format("income", f"SELECT * FROM ({use['sum']}) WHERE day = '{d}'"))
    con.close()
    jobs = {"load": dict(inputs=[], outputs=["sales"]), "bill": dict(inputs=["sales"], outputs=["bill"]), "sum": dict(inputs=["bill"], outputs=["income"]), "page": dict(inputs=["income"], outputs=[])}
    files = dict(alert=dict(id="A", day=TODAY, node="page", fired_at=f"{TODAY}T06:00:00", kind="value_mismatch", observed=shown, expected=ledger[TODAY]), jobs=jobs, ledger=ledger, sql=now, past_incidents=[],
                 changes=changes, metrics={t: {d: dict(rows=n) for d in DAYS} for t, n in (("sales", 150), ("bill", 90), ("income", 1))},
                 runs=[dict(job=j, day=d, status="SUCCESS", start=f"{d}T0{h}:00:00") for d in DAYS for h, j in enumerate(jobs, 1)])
    for name, value in files.items():
        (path / f"{name}.json").write_text(json.dumps(value))
    (path / "logs.jsonl").write_text(json.dumps(dict(ts=f"{TODAY}T02:00:00", node="load", level="INFO", msg="done")))
    return path


def named(found):
    return {s.removeprefix("change:") for s in (found["root"], *found["others_confirmed"]) if s}


@pytest.mark.parametrize("guilty", [["cap", "ship", "fee", "packing"], ["cap", "ship", "test", "gift", "staff"], ["cap", "ship", "fee", "packing", "test", "gift", "staff"]])
def test_four_to_seven_faults_are_all_named(tmp_path, guilty):
    found = investigate(folder(tmp_path / "in", guilty, agreed=["agreed"]))
    assert named(found) == set(guilty) and found["repair"]["status"] == "restored" and abs(found["repair"]["residual"]) <= 0.02
    shares = found["attribution"]["contributions"]
    assert len(shares) == len(guilty) and abs(sum(c["amount"] for c in shares.values()) - found["attribution"]["gap"]) < 0.1


def test_two_edits_that_hide_each_other_beside_a_third_fault(tmp_path):
    found = investigate(folder(tmp_path / "in", ["guard", "again", "ship"]))
    assert named(found) == {"guard", "again", "ship"} and found["repair"]["status"] == "restored"


def test_a_ledger_that_is_a_little_off_says_what_is_still_open(tmp_path):
    guilty = ["cap", "ship", "fee", "packing", "test", "gift", "staff"]
    found = investigate(folder(tmp_path / "in", guilty, agreed=["agreed"], off=0.004))
    assert not named(found) - set(guilty) or found["band"] == "LOW"
    if named(found) != set(guilty):
        assert found["band"] != "HIGH" and not found["closure"]["passed"] and any("still open" in r or "not ruled out" in r for r in found["closure"]["reasons"])


def test_doubled_rows_beside_three_faulty_edits_are_named_as_well(tmp_path):
    guilty = ["cap", "ship", "fee"]
    path = folder(tmp_path / "in", guilty)
    con = duckdb.connect(str(path / "snapshot.duckdb"))
    con.execute(f"INSERT INTO sales SELECT * FROM sales WHERE day = '{TODAY}' AND id % 4 = 0")
    sql = json.loads((path / "sql.json").read_text())
    for table, step in (("bill", "bill"), ("income", "sum")):
        con.execute(f"DELETE FROM {table} WHERE day = '{TODAY}'")
        con.execute(f"INSERT INTO {table} SELECT * FROM ({sql[step]}) WHERE day = '{TODAY}'")
    shown, rows = con.execute(f"SELECT total FROM income WHERE day = '{TODAY}'").fetchone()[0], con.execute(f"SELECT COUNT(*) FROM sales WHERE day = '{TODAY}'").fetchone()[0]
    con.close()
    (path / "alert.json").write_text(json.dumps(json.loads((path / "alert.json").read_text()) | dict(observed=shown)))
    metrics = json.loads((path / "metrics.json").read_text())
    metrics["sales"][TODAY] = dict(rows=rows, dup_share=round(1 - 150 / rows, 4))
    (path / "metrics.json").write_text(json.dumps(metrics))
    found = investigate(path)
    assert set(found["causes"]) == {*(f"change:{g}" for g in guilty), "job:load"} and found["repair"]["status"] == "restored" and found["repair"]["basis"] == "reproduced"
